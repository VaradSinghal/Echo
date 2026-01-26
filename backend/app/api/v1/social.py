from fastapi import APIRouter, HTTPException, Depends, Cookie
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.services.orchestration import OrchestrationService
from app.db.repositories import social_feedback_repo
from app.tasks.social_tasks import process_social_post_task

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


class MonitorPostRequest(BaseModel):
    post_id: str
    repo_full_name: str
    platform: str = "twitter"


@router.post("/monitor")
async def monitor_social_post(
    request: MonitorPostRequest,
    token: str = Depends(get_github_token)
):
    """
    Monitor social media post and process comments
    Supports twitter, linkedin, and reddit
    """
    orchestration = OrchestrationService()
    
    result = await orchestration.process_social_post(
        post_id=request.post_id,
        platform=request.platform,
        repo_full_name=request.repo_full_name,
        github_token=token
    )
    
    return result


@router.get("/feedback")
async def list_feedback(
    repo_full_name: Optional[str] = None,
    token: str = Depends(get_github_token)
):
    """List ingested feedback, optionally filtered by repository"""
    if repo_full_name:
        all_feedback = social_feedback_repo.get_by_repo(repo_full_name)
    else:
        all_feedback = social_feedback_repo.get_all()
    
    # Sort by likes (descending) and created_at (descending)
    sorted_feedback = sorted(
        all_feedback,
        key=lambda x: (x.get("likes", 0), x.get("created_at", datetime.min)),
        reverse=True
    )[:100]
    
    return {
        "feedback": [
            {
                "id": f.get("id"),
                "platform": f.get("platform"),
                "author": f.get("author_username"),
                "text": f.get("text"),
                "likes": f.get("likes", 0),
                "replies": f.get("replies", 0),
                "reposts": f.get("reposts", 0),
                "priority_score": f.get("priority_score", 0.0),
                "status": f.get("status"),
                "has_embedding": f.get("has_embedding", False),
                "created_at": f.get("created_at").isoformat() if f.get("created_at") else None
            }
            for f in sorted_feedback
        ]
    }
