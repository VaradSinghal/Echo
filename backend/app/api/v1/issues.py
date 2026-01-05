from fastapi import APIRouter, HTTPException, Depends, Cookie
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.services.orchestration import OrchestrationService
from app.models.feedback_cluster import FeedbackCluster
from app.models.github_issue import GitHubIssue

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
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """Create GitHub issue from cluster (requires approval)"""
    cluster = db.query(FeedbackCluster).filter(
        FeedbackCluster.id == request.cluster_id
    ).first()
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    if cluster.status.value != "issue_synthesized":
        raise HTTPException(
            status_code=400,
            detail=f"Cluster status is {cluster.status.value}, must be 'issue_synthesized'"
        )
    
    orchestration = OrchestrationService()
    issue = await orchestration.create_github_issue(
        cluster=cluster,
        repo_full_name=request.repo_full_name,
        github_token=token,
        db=db
    )
    
    return {
        "issue_id": issue.id,
        "issue_number": issue.issue_number,
        "issue_url": issue.issue_url,
        "status": "created"
    }


@router.get("/pending")
async def list_pending_issues(
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """List clusters awaiting issue creation approval"""
    clusters = db.query(FeedbackCluster).filter(
        FeedbackCluster.status == "issue_synthesized"
    ).all()
    
    return {
        "clusters": [
            {
                "id": c.id,
                "issue_title": c.issue_title,
                "issue_description": c.issue_description,
                "average_priority_score": c.average_priority_score,
                "total_engagement": c.total_engagement,
                "feedback_count": len(c.feedback_ids)
            }
            for c in clusters
        ]
    }


@router.post("/{cluster_id}/approve")
async def approve_issue_creation(
    cluster_id: str,
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """Approve issue creation for a cluster"""
    cluster = db.query(FeedbackCluster).filter(
        FeedbackCluster.id == cluster_id
    ).first()
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    cluster.developer_approved = True
    cluster.status = "approved"
    db.commit()
    
    return {"status": "approved", "cluster_id": cluster_id}
