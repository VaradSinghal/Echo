"""
Celery tasks for code generation and verification
Legacy tasks - use codegen_tasks.py instead
"""
from app.celery_app import celery_app
from app.db.database import init_firebase


@celery_app.task(name="echo.generate_code")
def generate_code(cluster_id: str, repo_path: str):
    """Background task to generate code (legacy - use codegen_tasks.generate_code_task)"""
    init_firebase()
    # Legacy task - functionality moved to codegen_tasks.generate_code_task
    pass


@celery_app.task(name="echo.verify_implementation")
def verify_implementation(repo_path: str, pr_id: str):
    """Background task to verify implementation (legacy - use codegen_tasks.verify_code_task)"""
    init_firebase()
    # Legacy task - functionality moved to codegen_tasks.verify_code_task
    pass

