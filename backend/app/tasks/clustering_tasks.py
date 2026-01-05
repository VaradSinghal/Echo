"""
Celery tasks for clustering
"""
import asyncio
from celery import shared_task
from app.services.clustering import ClusteringService
from app.db.database import SessionLocal


def run_async(coro):
    """Helper to run async functions in sync context"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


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
        clusters = run_async(
            clustering_service.create_clusters(feedback_list, db)
        )
        
        return {
            "clusters_created": len(clusters),
            "cluster_ids": [c.id for c in clusters]
        }
    finally:
        db.close()
