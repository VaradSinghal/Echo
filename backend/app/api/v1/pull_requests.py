from fastapi import APIRouter, HTTPException, Depends, Cookie
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.services.orchestration import OrchestrationService
from app.models.github_issue import GitHubIssue

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


class CreatePRRequest(BaseModel):
    issue_id: str
    repo_full_name: str
    pr_title: str
    pr_body: str
    branch_name: str


@router.post("/create")
async def create_pr_and_close_issue(
    request: CreatePRRequest,
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """
    Create PR and close the associated issue
    Also DMs users that their feedback was implemented
    """
    issue = db.query(GitHubIssue).filter(
        GitHubIssue.id == request.issue_id
    ).first()
    
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    orchestration = OrchestrationService()
    result = await orchestration.create_pr_and_close_issue(
        issue=issue,
        repo_full_name=request.repo_full_name,
        github_token=token,
        pr_title=request.pr_title,
        pr_body=request.pr_body,
        branch_name=request.branch_name,
        db=db
    )
    
    return result


@router.get("/issues")
async def list_issues(
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """List all GitHub issues"""
    issues = db.query(GitHubIssue).order_by(
        GitHubIssue.created_at.desc()
    ).limit(100).all()
    
    return {
        "issues": [
            {
                "id": issue.id,
                "issue_number": issue.issue_number,
                "issue_url": issue.issue_url,
                "title": issue.title,
                "status": issue.status.value,
                "repo_full_name": issue.repo_full_name,
                "created_at": issue.created_at.isoformat() if issue.created_at else None,
                "closed_at": issue.closed_at.isoformat() if issue.closed_at else None
            }
            for issue in issues
        ]
    }
