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
    repo_full_name: Optional[str] = None  # Optional - will use issue's repo if not provided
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
    
    # Get repository from issue if not provided
    repo_full_name = request.repo_full_name or issue.get("repo_full_name")
    if not repo_full_name:
        raise HTTPException(
            status_code=400,
            detail="No repository associated with issue. Please provide repo_full_name."
        )
    
    orchestration = OrchestrationService()
    result = await orchestration.create_pr_and_close_issue(
        issue=issue,
        repo_full_name=repo_full_name,
        github_token=token,
        pr_title=request.pr_title,
        pr_body=request.pr_body,
        branch_name=request.branch_name
    )
    
    return result


@router.get("")
async def list_all_pull_requests(
    repo_full_name: Optional[str] = None,
    token: str = Depends(get_github_token)
):
    """List pull requests created by Echo, optionally filtered by repo"""
    from app.db.repositories import pull_request_repo
    
    if repo_full_name:
        all_prs = pull_request_repo.get_by_repo(repo_full_name)
    else:
        all_prs = pull_request_repo.get_all()
    
    # Sort by created_at descending
    sorted_prs = sorted(
        all_prs,
        key=lambda x: x.get("created_at") or datetime.min,
        reverse=True
    )
    
    return {
        "pull_requests": [
            {
                "id": pr.get("id"),
                "pr_number": pr.get("pr_number"),
                "pr_url": pr.get("pr_url"),
                "title": pr.get("title"),
                "status": pr.get("status"),
                "repo_full_name": pr.get("repo_full_name"),
                "cluster_id": pr.get("cluster_id"),
                "issue_id": pr.get("issue_id"),
                "confidence_score": pr.get("confidence_score", 0),
                "tests_passing": pr.get("tests_passing", False),
                "build_passing": pr.get("build_passing", False),
                "lint_passing": pr.get("lint_passing", False),
                "created_at": pr.get("created_at").isoformat() if pr.get("created_at") else None,
                "updated_at": pr.get("updated_at").isoformat() if pr.get("updated_at") else None,
            }
            for pr in sorted_prs
        ]
    }
