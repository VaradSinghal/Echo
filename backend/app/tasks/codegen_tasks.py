"""
Celery tasks for code generation and verification
"""
from celery import shared_task
from app.services.code_generation import CodeGenerationService
from app.services.verification import VerificationService
from app.db.database import init_firebase
from app.db.repositories import feedback_cluster_repo, repository_analysis_repo, pull_request_repo
from app.utils.async_helpers import run_async


@shared_task
def generate_code_task(cluster_id: str, repo_full_name: str = None, github_token: str = None):
    """Task to generate code for a cluster"""
    init_firebase()
    try:
        from app.services.repository_analysis import RepositoryAnalysisService
        
        cluster = feedback_cluster_repo.get_by_id(cluster_id)
        
        if not cluster:
            return {"error": "Cluster not found"}
        
        # Get repository from cluster if not provided
        if not repo_full_name:
            repo_full_name = cluster.get("github_repo_full_name")
            if not repo_full_name:
                return {"error": "No repository associated with cluster"}
        
        # Analyze repo if needed
        repo_analysis_service = RepositoryAnalysisService()
        repo_analysis = run_async(
            repo_analysis_service.analyze_repository(
                repo_full_name=repo_full_name,
                repo_url=f"https://github.com/{repo_full_name}",
                github_token=github_token
            )
        )
        
        # Generate code
        code_service = CodeGenerationService()
        result = run_async(
            code_service.generate_test_first_implementation(
                cluster=cluster,
                repo_analysis=repo_analysis,
                issue_description=cluster.get("issue_description") or ""
            )
        )
        
        return {
            "test_files": len(result.get("test_files", [])),
            "impl_files": len(result.get("implementation_files", []))
        }
    except Exception as e:
        print(f"Error in generate_code_task: {e}")
        raise


@shared_task
def verify_code_task(pr_id: str):
    """Task to verify generated code"""
    init_firebase()
    try:
        from pathlib import Path
        from app.core.config import settings
        
        pr = pull_request_repo.get_by_id(pr_id)
        
        if not pr:
            return {"error": "PR not found"}
        
        repo_analysis = repository_analysis_repo.get_by_repo(pr.get("repo_full_name"))
        
        if not repo_analysis:
            return {"error": "Repository analysis not found"}
        
        verification_service = VerificationService()
        result = run_async(
            verification_service.verify_implementation(
                repo_path=Path(settings.SANDBOX_BASE_PATH) / pr.get("repo_full_name").replace("/", "_"),
                repo_analysis=repo_analysis,
                pr=pr
            )
        )
        
        # Update PR
        pull_request_repo.update(pr_id, {
            "verification_result": result,
            "tests_passing": result.get("tests_passed", False),
            "build_passing": result.get("build_passed", False),
            "lint_passing": result.get("lint_passed", False),
            "retry_count": pr.get("retry_count", 0) + 1
        })
        
        return result
    except Exception as e:
        print(f"Error in verify_code_task: {e}")
        raise

