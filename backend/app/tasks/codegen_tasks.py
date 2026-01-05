"""
Celery tasks for code generation and verification
"""
import asyncio
from celery import shared_task
from app.services.code_generation import CodeGenerationService
from app.services.verification import VerificationService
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
def generate_code_task(cluster_id: str, repo_full_name: str, github_token: str):
    """Task to generate code for a cluster"""
    db = SessionLocal()
    try:
        from app.models.feedback_cluster import FeedbackCluster
        from app.models.repository_analysis import RepositoryAnalysis
        from app.services.repository_analysis import RepositoryAnalysisService
        
        cluster = db.query(FeedbackCluster).filter(
            FeedbackCluster.id == cluster_id
        ).first()
        
        if not cluster:
            return {"error": "Cluster not found"}
        
        # Analyze repo if needed
        repo_analysis_service = RepositoryAnalysisService()
        repo_analysis = run_async(
            repo_analysis_service.analyze_repository(
                repo_full_name=repo_full_name,
                repo_url=f"https://github.com/{repo_full_name}",
                github_token=github_token,
                db=db
            )
        )
        
        # Generate code
        code_service = CodeGenerationService()
        result = run_async(
            code_service.generate_test_first_implementation(
                cluster=cluster,
                repo_analysis=repo_analysis,
                issue_description=cluster.issue_description or "",
                db=db
            )
        )
        
        return {
            "test_files": len(result.get("test_files", [])),
            "impl_files": len(result.get("implementation_files", []))
        }
    finally:
        db.close()


@shared_task
def verify_code_task(pr_id: str):
    """Task to verify generated code"""
    db = SessionLocal()
    try:
        from app.models.pull_request import PullRequest
        from app.models.repository_analysis import RepositoryAnalysis
        from pathlib import Path
        from app.core.config import settings
        
        pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
        
        if not pr:
            return {"error": "PR not found"}
        
        repo_analysis = db.query(RepositoryAnalysis).filter(
            RepositoryAnalysis.repo_full_name == pr.repo_full_name
        ).first()
        
        if not repo_analysis:
            return {"error": "Repository analysis not found"}
        
        verification_service = VerificationService()
        result = run_async(
            verification_service.verify_implementation(
                repo_path=Path(settings.SANDBOX_BASE_PATH) / pr.repo_full_name.replace("/", "_"),
                repo_analysis=repo_analysis,
                pr=pr
            )
        )
        
        # Update PR
        pr.verification_result = result
        pr.tests_passing = result.get("tests_passed", False)
        pr.build_passing = result.get("build_passed", False)
        pr.lint_passing = result.get("lint_passed", False)
        pr.retry_count += 1
        
        db.commit()
        
        return result
    finally:
        db.close()

