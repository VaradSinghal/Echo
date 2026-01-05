"""
Celery configuration
"""
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "echo",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes
    task_soft_time_limit=240,  # 4 minutes
    worker_prefetch_multiplier=1,  # Reduce prefetching
    worker_max_tasks_per_child=50,  # Restart workers after 50 tasks
)

# Import tasks
from app.tasks import social_tasks, clustering_tasks, codegen_tasks
