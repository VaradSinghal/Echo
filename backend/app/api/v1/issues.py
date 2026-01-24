from fastapi import APIRouter, HTTPException, Depends, Cookie
from pydantic import BaseModel
from typing import Optional
from app.services.orchestration import OrchestrationService
from app.db.repositories import feedback_cluster_repo, github_issue_repo

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


class CreateIssueRequest(BaseModel):
    cluster_id: str
    repo_full_name: Optional[str] = None  # Optional - will use cluster's repo if not provided


@router.post("/create")
async def create_issue(
    request: CreateIssueRequest,
    token: str = Depends(get_github_token)
):
    """Create GitHub issue from cluster (requires approval)"""
    from app.services.github_integration import GitHubIntegrationService
    
    cluster = feedback_cluster_repo.get_by_id(request.cluster_id)
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    if cluster.get("status") != "issue_synthesized":
        raise HTTPException(
            status_code=400,
            detail=f"Cluster status is {cluster.get('status')}, must be 'issue_synthesized'"
        )
    
    # Get repository from cluster if not provided
    repo_full_name = request.repo_full_name or cluster.get("github_repo_full_name")
    if not repo_full_name:
        raise HTTPException(
            status_code=400,
            detail="No repository associated with cluster. Please provide repo_full_name."
        )
    
    # Create issue using GitHub integration
    github_service = GitHubIntegrationService()
    issue_data = await github_service.create_issue(
        repo_full_name=repo_full_name,
        title=cluster.get("issue_title", "User Feedback Issue"),
        body=cluster.get("issue_description", ""),
        github_token=token
    )
    
    # Save issue to database
    issue_dict = {
        "repo_full_name": repo_full_name,
        "cluster_id": request.cluster_id,
        "issue_number": issue_data["number"],
        "issue_url": issue_data["url"],
        "title": cluster.get("issue_title", ""),
        "body": cluster.get("issue_description", ""),
        "status": "created"
    }
    issue_id = github_issue_repo.create_issue(issue_dict)
    issue_dict["id"] = issue_id
    
    # Update cluster with issue info
    feedback_cluster_repo.update(request.cluster_id, {
        "github_issue_number": issue_data["number"],
        "github_issue_url": issue_data["url"],
        "github_repo_full_name": repo_full_name,
        "status": "issue_created"
    })
    
    return {
        "issue_id": issue_dict.get("id"),
        "issue_number": issue_dict.get("issue_number"),
        "issue_url": issue_dict.get("issue_url"),
        "status": "created"
    }


@router.get("/pending")
async def list_pending_issues(
    token: str = Depends(get_github_token)
):
    """List clusters awaiting issue creation approval"""
    from app.models.enums import ClusterStatus
    clusters = feedback_cluster_repo.get_by_status(ClusterStatus.ISSUE_SYNTHESIZED)
    
    return {
        "clusters": [
            {
                "id": c.get("id"),
                "issue_title": c.get("issue_title"),
                "issue_description": c.get("issue_description"),
                "average_priority_score": c.get("average_priority_score", 0.0),
                "total_engagement": c.get("total_engagement", 0),
                "feedback_count": len(c.get("feedback_ids", []))
            }
            for c in clusters
        ]
    }


@router.post("/{cluster_id}/approve")
async def approve_issue_creation(
    cluster_id: str,
    token: str = Depends(get_github_token)
):
    """Approve issue creation for a cluster"""
    cluster = feedback_cluster_repo.get_by_id(cluster_id)
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    feedback_cluster_repo.update(cluster_id, {
        "developer_approved": True,
        "status": "approved"
    })
    
    return {"status": "approved", "cluster_id": cluster_id}


@router.get("")
async def list_all_issues(
    repo_full_name: Optional[str] = None,
    token: str = Depends(get_github_token)
):
    """List GitHub issues created by Echo, optionally filtered by repo"""
    from datetime import datetime
    if repo_full_name:
        all_issues = github_issue_repo.get_by_repo(repo_full_name)
    else:
        all_issues = github_issue_repo.get_all()
    
    # Sort by created_at descending
    sorted_issues = sorted(
        all_issues,
        key=lambda x: x.get("created_at") or datetime.min,
        reverse=True
    )
    
    return {
        "issues": [
            {
                "id": issue.get("id"),
                "issue_number": issue.get("issue_number"),
                "issue_url": issue.get("issue_url"),
                "title": issue.get("title"),
                "status": issue.get("status"),
                "repo_full_name": issue.get("repo_full_name"),
                "cluster_id": issue.get("cluster_id"),
                "created_at": issue.get("created_at").isoformat() if issue.get("created_at") else None,
                "updated_at": issue.get("updated_at").isoformat() if issue.get("updated_at") else None,
            }
            for issue in sorted_issues
        ]
    }
