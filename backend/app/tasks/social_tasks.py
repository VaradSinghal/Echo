"""
Celery tasks for social media ingestion
"""
from celery import shared_task
from app.services.social_ingestion import SocialIngestionService
from app.services.prioritization import PrioritizationService
from app.db.database import init_firebase
from app.utils.async_helpers import run_async


@shared_task
def ingest_feedback_task(post_id: str, platform: str):
    """Task to ingest social media feedback"""
    init_firebase()
    try:
        ingestion_service = SocialIngestionService()
        feedback_list = run_async(
            ingestion_service.ingest_post_replies(post_id, platform)
        )
        
        # Prioritize
        prioritization_service = PrioritizationService()
        high_priority = run_async(
            prioritization_service.prioritize_feedback(feedback_list)
        )
        
        return {
            "total_feedback": len(feedback_list),
            "high_priority": len(high_priority)
        }
    except Exception as e:
        print(f"Error in ingest_feedback_task: {e}")
        raise


@shared_task
def process_social_post_task(post_id: str, platform: str, repo_full_name: str, github_token: str):
    """Full pipeline task for processing social post"""
    from app.services.orchestration import OrchestrationService
    
    init_firebase()
    try:
        orchestration = OrchestrationService()
        result = run_async(
            orchestration.process_social_post(
                post_id=post_id,
                platform=platform,
                repo_full_name=repo_full_name,
                github_token=github_token
            )
        )
        
        return result
    except Exception as e:
        print(f"Error in process_social_post_task: {e}")
        raise
