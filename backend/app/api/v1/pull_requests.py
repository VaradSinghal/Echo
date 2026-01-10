from fastapi import APIRouter, HTTPException, Depends, Cookie
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.services.orchestration import OrchestrationService
from app.db.repositories import github_issue_repo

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
    token: str = Depends(get_github_token)
):
    """
    Create PR and close the associated issue
    Also DMs users that their feedback was implemented
    """
    issue = github_issue_repo.get_by_id(request.issue_id)
    
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    orchestration = OrchestrationService()
    result = await orchestration.create_pr_and_close_issue(
        issue=issue,
        repo_full_name=request.repo_full_name,
        github_token=token,
        pr_title=request.pr_title,
        pr_body=request.pr_body,
        branch_name=request.branch_name
    )
    
    return result


@router.get("/issues")
async def list_issues(
    token: str = Depends(get_github_token)
):
    """List all GitHub issues"""
    all_issues = github_issue_repo.get_all()
    
    # Sort by created_at descending and limit to 100
    sorted_issues = sorted(
        all_issues,
        key=lambda x: x.get("created_at", datetime.min),
        reverse=True
    )[:100]
    
    return {
        "issues": [
            {
                "id": issue.get("id"),
                "issue_number": issue.get("issue_number"),
                "issue_url": issue.get("issue_url"),
                "title": issue.get("title"),
                "status": issue.get("status"),
                "repo_full_name": issue.get("repo_full_name"),
                "created_at": issue.get("created_at").isoformat() if issue.get("created_at") else None,
                "closed_at": issue.get("closed_at").isoformat() if issue.get("closed_at") else None
            }
            for issue in sorted_issues
        ]
    }
