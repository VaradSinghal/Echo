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
    repo_full_name: str


@router.post("/create")
async def create_issue(
    request: CreateIssueRequest,
    token: str = Depends(get_github_token)
):
    """Create GitHub issue from cluster (requires approval)"""
    cluster = feedback_cluster_repo.get_by_id(request.cluster_id)
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    if cluster.get("status") != "issue_synthesized":
        raise HTTPException(
            status_code=400,
            detail=f"Cluster status is {cluster.get('status')}, must be 'issue_synthesized'"
        )
    
    orchestration = OrchestrationService()
    issue = await orchestration.create_github_issue(
        cluster=cluster,
        repo_full_name=request.repo_full_name,
        github_token=token
    )
    
    return {
        "issue_id": issue.get("id"),
        "issue_number": issue.get("issue_number"),
        "issue_url": issue.get("issue_url"),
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
