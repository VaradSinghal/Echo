"""
Celery tasks for clustering
"""
from celery import shared_task
from app.services.clustering import ClusteringService
from app.db.database import SessionLocal


@shared_task
def cluster_feedback_task(feedback_ids: list):
    """Task to cluster feedback"""
    db = SessionLocal()
    try:
        from app.models.social_feedback import SocialFeedback
        
        feedback_list = db.query(SocialFeedback).filter(
            SocialFeedback.id.in_(feedback_ids)
        ).all()
        
        clustering_service = ClusteringService()
        clusters = clustering_service.create_clusters(feedback_list, db)
        
        return {
            "clusters_created": len(clusters),
            "cluster_ids": [c.id for c in clusters]
        }
    finally:
        db.close()
