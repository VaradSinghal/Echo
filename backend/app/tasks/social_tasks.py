"""
Celery tasks for social media ingestion
"""
import asyncio
from celery import shared_task
from app.services.social_ingestion import SocialIngestionService
from app.services.prioritization import PrioritizationService
from app.db.database import SessionLocal
from app.models.social_feedback import SocialFeedback


def run_async(coro):
    """Helper to run async functions in sync context"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


@shared_task
def ingest_feedback_task(post_id: str, platform: str):
    """Task to ingest social media feedback"""
    db = SessionLocal()
    try:
        ingestion_service = SocialIngestionService()
        feedback_list = run_async(
            ingestion_service.ingest_post_replies(post_id, platform, db)
        )
        
        # Prioritize
        prioritization_service = PrioritizationService()
        high_priority = run_async(
            prioritization_service.prioritize_feedback(feedback_list, db)
        )
        
        return {
            "total_feedback": len(feedback_list),
            "high_priority": len(high_priority)
        }
    finally:
        db.close()


@shared_task
def process_social_post_task(post_id: str, platform: str, repo_full_name: str, github_token: str):
    """Full pipeline task for processing social post"""
    from app.services.orchestration import OrchestrationService
    
    db = SessionLocal()
    try:
        orchestration = OrchestrationService()
        clusters = run_async(
            orchestration.process_social_post(
                post_id=post_id,
                platform=platform,
                repo_full_name=repo_full_name,
                github_token=github_token,
                db=db
            )
        )
        
        return {
            "clusters_created": len(clusters),
            "cluster_ids": [c.id for c in clusters]
        }
    finally:
        db.close()
