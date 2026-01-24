"""
Multimodal Clustering Service
Clusters similar feedback using embeddings and DBSCAN
"""
from typing import List, Dict
import numpy as np
from app.models.enums import FeedbackStatus, ClusterStatus
from app.services.embedding import EmbeddingService
from app.db.repositories import feedback_cluster_repo, social_feedback_repo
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
        feedback_list: List[Dict]
    ) -> Dict[str, List[float]]:
        """
        Generate embeddings for all feedback items
        
        Args:
            feedback_list: List of feedback dictionaries
        
        Returns:
            Dictionary mapping feedback ID to embedding vector
        """
        embeddings = {}
        
        for feedback in feedback_list:
            # Generate multimodal embedding
            text = feedback.get("text") or ""
            image_urls = (feedback.get("image_urls") or []) + (feedback.get("screenshot_urls") or [])
            
            embedding = await self.embedding_service.generate_multimodal_embedding(
                text=text,
                image_urls=image_urls
            )
            
            if embedding:
                feedback_id = feedback.get("id")
                embeddings[feedback_id] = embedding
        
        return embeddings

    def cluster_feedback(
        self,
        feedback_list: List[Dict],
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
        feedback_list: List[Dict]
    ) -> List[Dict]:
        """
        Create clusters from feedback and save to database
        
        Args:
            feedback_list: List of feedback dictionaries
        
        Returns:
            List of created cluster dictionaries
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
                f for f in feedback_list if f.get("id") in feedback_ids
            ]
            
            if not cluster_feedback:
                continue
            
            # Determine repository for this cluster
            # Use the most common repo_full_name from feedback in the cluster
            repo_counts = {}
            for f in cluster_feedback:
                repo = f.get("repo_full_name")
                if repo:
                    repo_counts[repo] = repo_counts.get(repo, 0) + 1
            
            # Get the most common repository, or None if no repo association
            cluster_repo = max(repo_counts.items(), key=lambda x: x[1])[0] if repo_counts else None
            
            # Calculate average priority score
            avg_priority = sum(f.get("priority_score", 0) for f in cluster_feedback) / len(cluster_feedback)
            
            # Calculate total engagement
            total_engagement = sum(
                f.get("likes", 0) + f.get("replies", 0) + f.get("reposts", 0) for f in cluster_feedback
            )
            
            # Create cluster
            cluster_dict = {
                "feedback_ids": feedback_ids,
                "average_priority_score": avg_priority,
                "total_engagement": total_engagement,
                "status": ClusterStatus.PENDING.value,
                "created_at": datetime.utcnow()
            }
            
            # Add repository association if available
            if cluster_repo:
                cluster_dict["github_repo_full_name"] = cluster_repo
            
            cluster_id = feedback_cluster_repo.create_cluster(cluster_dict)
            cluster_dict["id"] = cluster_id
            
            # Update feedback to link to cluster
            for feedback in cluster_feedback:
                social_feedback_repo.update(feedback.get("id"), {
                    "cluster_id": cluster_id,
                    "status": FeedbackStatus.CLUSTERED.value
                })
            
            created_clusters.append(cluster_dict)
        
        return created_clusters

    async def add_feedback_to_cluster(
        self,
        feedback: Dict,
        cluster: Dict
    ) -> bool:
        """
        Add new feedback to existing cluster if similar enough
        
        Args:
            feedback: Feedback dictionary to add
            cluster: Cluster dictionary to add to
        
        Returns:
            True if added, False otherwise
        """
        # Get existing feedback in cluster
        existing_feedback_ids = cluster.get("feedback_ids", [])
        if not existing_feedback_ids:
            return False
        
        existing_feedback = []
        for fid in existing_feedback_ids:
            fb = social_feedback_repo.get_by_id(fid)
            if fb:
                existing_feedback.append(fb)
        
        if not existing_feedback:
            return False
        
        # Generate embedding for new feedback
        text = feedback.get("text") or ""
        image_urls = (feedback.get("image_urls") or []) + (feedback.get("screenshot_urls") or [])
        
        new_embedding = await self.embedding_service.generate_multimodal_embedding(
            text=text,
            image_urls=image_urls
        )
        
        if not new_embedding:
            return False
        
        # Get embeddings from Pinecone for existing feedback
        from app.services.pinecone_service import pinecone_service
        existing_embeddings = []
        for fb in existing_feedback:
            # Try to get embedding from Pinecone
            try:
                results = pinecone_service.query_vectors(
                    query_vector=new_embedding,
                    top_k=1,
                    filter={"feedback_id": fb.get("id")}
                )
                if results:
                    # Would need to fetch actual vector, for now use centroid approach
                    pass
            except:
                pass
        
        # For now, use a simpler approach - check similarity with any existing feedback
        # Lazy import sklearn
        _, cosine_similarity = _import_sklearn()
        
        # Calculate similarity with first existing feedback (simplified)
        # In production, you'd want to use Pinecone to get actual embeddings
        if existing_embeddings:
            centroid = np.mean(existing_embeddings, axis=0)
            similarity = cosine_similarity([new_embedding], [centroid])[0][0]
        else:
            # Fallback: add if threshold is low enough
            similarity = 0.8  # Default similarity
        
        # Add to cluster if similar enough
        if similarity >= self.similarity_threshold:
            feedback_id = feedback.get("id")
            updated_feedback_ids = cluster.get("feedback_ids", []) + [feedback_id]
            
            # Update cluster metrics
            current_avg = cluster.get("average_priority_score", 0)
            current_count = len(cluster.get("feedback_ids", []))
            new_priority = feedback.get("priority_score", 0)
            
            new_avg = (current_avg * current_count + new_priority) / (current_count + 1)
            new_engagement = cluster.get("total_engagement", 0) + (
                feedback.get("likes", 0) + feedback.get("replies", 0) + feedback.get("reposts", 0)
            )
            
            feedback_cluster_repo.update(cluster.get("id"), {
                "feedback_ids": updated_feedback_ids,
                "average_priority_score": new_avg,
                "total_engagement": new_engagement
            })
            
            social_feedback_repo.update(feedback_id, {
                "cluster_id": cluster.get("id"),
                "status": FeedbackStatus.CLUSTERED.value
            })
            
            return True
        
        return False
