from fastapi import APIRouter, HTTPException, Depends, Cookie
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.database import get_db
from app.services.orchestration import OrchestrationService
from app.tasks.social_tasks import process_social_post_task

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


class MonitorPostRequest(BaseModel):
    post_id: str
    platform: str  # "twitter" or "linkedin"
    repo_full_name: str


@router.post("/monitor")
async def monitor_post(
    request: MonitorPostRequest,
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """Start monitoring a social media post"""
    # Trigger async task
    task = process_social_post_task.delay(
        post_id=request.post_id,
        platform=request.platform,
        repo_full_name=request.repo_full_name,
        github_token=token
    )
    
    return {
        "task_id": task.id,
        "status": "processing",
        "message": "Started monitoring post"
    }


@router.get("/feedback")
async def list_feedback(
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """List all ingested feedback"""
    from app.models.social_feedback import SocialFeedback
    
    feedback = db.query(SocialFeedback).order_by(
        SocialFeedback.created_at.desc()
    ).limit(100).all()
    
    return {
        "feedback": [
            {
                "id": f.id,
                "platform": f.platform,
                "author": f.author_username,
                "text": f.text,
                "priority_score": f.priority_score,
                "status": f.status.value,
                "created_at": f.created_at.isoformat() if f.created_at else None
            }
            for f in feedback
        ]
    }
