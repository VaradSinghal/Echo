"""
Multimodal Clustering Service
Clusters similar feedback using embeddings and DBSCAN
"""
from typing import List, Dict
from sqlalchemy.orm import Session
import numpy as np
from app.models.social_feedback import SocialFeedback
from app.models.feedback_cluster import FeedbackCluster
from app.models.enums import FeedbackStatus, ClusterStatus
from app.services.embedding import EmbeddingService
from app.core.config import settings
from datetime import datetime

# Lazy import sklearn to avoid loading it in all worker processes at startup
def _import_sklearn():
    """Lazy import sklearn modules"""
    from sklearn.cluster import DBSCAN
    from sklearn.metrics.pairwise import cosine_similarity
    return DBSCAN, cosine_similarity


class ClusteringService:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.similarity_threshold = settings.CLUSTERING_SIMILARITY_THRESHOLD
        self.min_cluster_size = settings.CLUSTERING_MIN_CLUSTER_SIZE

    async def generate_embeddings_for_feedback(
        self,
        feedback_list: List[SocialFeedback]
    ) -> Dict[str, List[float]]:
        """
        Generate embeddings for all feedback items
        
        Args:
            feedback_list: List of SocialFeedback objects
        
        Returns:
            Dictionary mapping feedback ID to embedding vector
        """
        embeddings = {}
        
        for feedback in feedback_list:
            # Generate multimodal embedding
            embedding = await self.embedding_service.generate_multimodal_embedding(
                text=feedback.text or "",
                image_urls=(feedback.image_urls or []) + (feedback.screenshot_urls or [])
            )
            
            if embedding:
                embeddings[feedback.id] = embedding
                # Update feedback with embedding
                feedback.embedding = embedding
        
        return embeddings

    def cluster_feedback(
        self,
        feedback_list: List[SocialFeedback],
        embeddings: Dict[str, List[float]]
    ) -> Dict[int, List[str]]:
        """
        Cluster feedback using DBSCAN based on embedding similarity
        
        Args:
            feedback_list: List of SocialFeedback objects
            embeddings: Dictionary mapping feedback ID to embedding
        
        Returns:
            Dictionary mapping cluster ID to list of feedback IDs
        """
        if not embeddings:
            return {}
        
        # Lazy import sklearn
        DBSCAN, cosine_similarity = _import_sklearn()
        
        # Prepare embedding matrix
        feedback_ids = list(embeddings.keys())
        embedding_matrix = np.array([embeddings[fid] for fid in feedback_ids])
        
        # Calculate cosine similarity matrix
        similarity_matrix = cosine_similarity(embedding_matrix)
        
        # Convert similarity to distance (1 - similarity)
        distance_matrix = 1 - similarity_matrix
        
        # Use DBSCAN with cosine distance
        # eps: maximum distance between samples in the same cluster
        # min_samples: minimum number of samples in a cluster
        eps = 1 - self.similarity_threshold  # Convert similarity threshold to distance
        clustering = DBSCAN(
            eps=eps,
            min_samples=self.min_cluster_size,
            metric="precomputed"
        )
        
        cluster_labels = clustering.fit_predict(distance_matrix)
        
        # Group feedback by cluster
        clusters = {}
        for idx, label in enumerate(cluster_labels):
            if label == -1:  # Noise point (no cluster)
                continue
            
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(feedback_ids[idx])
        
        return clusters

    async def create_clusters(
        self,
        feedback_list: List[SocialFeedback],
        db: Session
    ) -> List[FeedbackCluster]:
        """
        Create clusters from feedback and save to database
        
        Args:
            feedback_list: List of SocialFeedback objects
            db: Database session
        
        Returns:
            List of created FeedbackCluster objects
        """
        if not feedback_list:
            return []
        
        # Generate embeddings
        embeddings = await self.generate_embeddings_for_feedback(feedback_list)
        
        if not embeddings:
            return []
        
        # Cluster feedback
        clusters = self.cluster_feedback(feedback_list, embeddings)
        
        # Create cluster objects
        created_clusters = []
        
        for cluster_id, feedback_ids in clusters.items():
            # Get feedback objects for this cluster
            cluster_feedback = [
                f for f in feedback_list if f.id in feedback_ids
            ]
            
            if not cluster_feedback:
                continue
            
            # Calculate average priority score
            avg_priority = sum(f.priority_score for f in cluster_feedback) / len(cluster_feedback)
            
            # Calculate total engagement
            total_engagement = sum(
                f.likes + f.replies + f.reposts for f in cluster_feedback
            )
            
            # Create cluster
            cluster = FeedbackCluster(
                feedback_ids=feedback_ids,
                average_priority_score=avg_priority,
                total_engagement=total_engagement,
                status=ClusterStatus.PENDING,
                created_at=datetime.utcnow()
            )
            
            db.add(cluster)
            db.commit()
            db.refresh(cluster)
            
            # Update feedback to link to cluster
            for feedback in cluster_feedback:
                feedback.cluster_id = cluster.id
                feedback.status = FeedbackStatus.CLUSTERED
            
            db.commit()
            
            created_clusters.append(cluster)
        
        return created_clusters

    async def add_feedback_to_cluster(
        self,
        feedback: SocialFeedback,
        cluster: FeedbackCluster,
        db: Session
    ) -> bool:
        """
        Add new feedback to existing cluster if similar enough
        
        Args:
            feedback: SocialFeedback to add
            cluster: FeedbackCluster to add to
            db: Database session
        
        Returns:
            True if added, False otherwise
        """
        # Get existing feedback in cluster
        existing_feedback = db.query(SocialFeedback).filter(
            SocialFeedback.id.in_(cluster.feedback_ids)
        ).all()
        
        if not existing_feedback:
            return False
        
        # Generate embedding for new feedback
        new_embedding = await self.embedding_service.generate_multimodal_embedding(
            text=feedback.text or "",
            image_urls=(feedback.image_urls or []) + (feedback.screenshot_urls or [])
        )
        
        if not new_embedding:
            return False
        
        # Check similarity with cluster centroid
        existing_embeddings = [
            f.embedding for f in existing_feedback if f.embedding
        ]
        
        if not existing_embeddings:
            return False
        
        # Calculate centroid
        centroid = np.mean(existing_embeddings, axis=0)
        
        # Lazy import sklearn
        _, cosine_similarity = _import_sklearn()
        
        # Calculate similarity
        similarity = cosine_similarity(
            [new_embedding],
            [centroid]
        )[0][0]
        
        # Add to cluster if similar enough
        if similarity >= self.similarity_threshold:
            cluster.feedback_ids.append(feedback.id)
            feedback.cluster_id = cluster.id
            feedback.status = FeedbackStatus.CLUSTERED
            
            # Update cluster metrics
            cluster.average_priority_score = (
                cluster.average_priority_score * (len(cluster.feedback_ids) - 1) +
                feedback.priority_score
            ) / len(cluster.feedback_ids)
            cluster.total_engagement += feedback.likes + feedback.replies + feedback.reposts
            
            db.commit()
            return True
        
        return False
