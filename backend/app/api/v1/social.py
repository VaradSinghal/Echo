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
    repo_full_name: str


@router.post("/monitor")
async def monitor_twitter_post(
    request: MonitorPostRequest,
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """
    Monitor Twitter post and process comments
    Creates issue from most liked comment
    """
    orchestration = OrchestrationService()
    
    result = await orchestration.process_twitter_post(
        post_id=request.post_id,
        repo_full_name=request.repo_full_name,
        github_token=token,
        db=db
    )
    
    return result


@router.get("/feedback")
async def list_feedback(
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """List all ingested feedback, sorted by likes"""
    from app.models.social_feedback import SocialFeedback
    
    feedback = db.query(SocialFeedback).order_by(
        SocialFeedback.likes.desc(),
        SocialFeedback.created_at.desc()
    ).limit(100).all()
    
    return {
        "feedback": [
            {
                "id": f.id,
                "platform": f.platform,
                "author": f.author_username,
                "text": f.text,
                "likes": f.likes,
                "replies": f.replies,
                "reposts": f.reposts,
                "priority_score": f.priority_score,
                "status": f.status.value,
                "has_embedding": f.embedding is not None,
                "created_at": f.created_at.isoformat() if f.created_at else None
            }
            for f in feedback
        ]
    }
