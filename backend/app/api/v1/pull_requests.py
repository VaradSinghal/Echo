from fastapi import APIRouter, HTTPException, Depends, Cookie
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.services.orchestration import OrchestrationService
from app.models.feedback_cluster import FeedbackCluster
from app.models.github_issue import GitHubIssue
from app.models.pull_request import PullRequest

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


class GeneratePRRequest(BaseModel):
    cluster_id: str
    issue_id: str
    repo_full_name: str


@router.post("/generate")
async def generate_pr(
    request: GeneratePRRequest,
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """Generate code and create PR (requires approval)"""
    cluster = db.query(FeedbackCluster).filter(
        FeedbackCluster.id == request.cluster_id
    ).first()
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    issue = db.query(GitHubIssue).filter(
        GitHubIssue.id == request.issue_id
    ).first()
    
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    orchestration = OrchestrationService()
    pr = await orchestration.generate_and_create_pr(
        cluster=cluster,
        issue=issue,
        repo_full_name=request.repo_full_name,
        github_token=token,
        db=db
    )
    
    return {
        "pr_id": pr.id,
        "pr_number": pr.pr_number,
        "pr_url": pr.pr_url,
        "branch_name": pr.branch_name,
        "status": pr.status.value,
        "confidence_score": pr.confidence_score
    }


@router.get("/pending")
async def list_pending_prs(
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """List PRs awaiting approval"""
    prs = db.query(PullRequest).filter(
        PullRequest.status.in_(["draft", "awaiting_approval", "code_generating"])
    ).all()
    
    return {
        "pull_requests": [
            {
                "id": pr.id,
                "title": pr.title,
                "repo_full_name": pr.repo_full_name,
                "status": pr.status.value,
                "confidence_score": pr.confidence_score,
                "tests_passing": pr.tests_passing,
                "build_passing": pr.build_passing,
                "lint_passing": pr.lint_passing
            }
            for pr in prs
        ]
    }


@router.post("/{pr_id}/approve")
async def approve_pr(
    pr_id: str,
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """Approve PR creation"""
    pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
    
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    
    pr.developer_approved = True
    pr.status = "approved"
    db.commit()
    
    return {"status": "approved", "pr_id": pr_id}

