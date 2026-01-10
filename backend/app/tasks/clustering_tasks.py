"""
Celery tasks for clustering
"""
from celery import shared_task
from app.services.clustering import ClusteringService
from app.db.database import init_firebase
from app.db.repositories import social_feedback_repo
from app.utils.async_helpers import run_async


@shared_task
def cluster_feedback_task(feedback_ids: list):
    """Task to cluster feedback"""
    init_firebase()
    try:
        feedback_list = []
        for feedback_id in feedback_ids:
            feedback = social_feedback_repo.get_by_id(feedback_id)
            if feedback:
                feedback_list.append(feedback)
        
        clustering_service = ClusteringService()
        clusters = run_async(
            clustering_service.create_clusters(feedback_list)
        )
        
        return {
            "clusters_created": len(clusters),
            "cluster_ids": [c.get("id") for c in clusters]
        }
    except Exception as e:
        print(f"Error in cluster_feedback_task: {e}")
        raise
