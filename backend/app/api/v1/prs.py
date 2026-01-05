from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.pull_request import PullRequest

router = APIRouter()


@router.get("/")
async def list_prs(db: Session = Depends(get_db)):
    """List all pull requests"""
    prs = db.query(PullRequest).all()
    return {
        "success": True,
        "prs": [
            {
                "id": pr.id,
                "title": pr.title,
                "pr_url": pr.pr_url,
                "status": pr.status.value,
                "confidence_score": pr.confidence_score
            }
            for pr in prs
        ]
    }


@router.get("/{pr_id}")
async def get_pr(pr_id: str, db: Session = Depends(get_db)):
    """Get PR details"""
    pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
    
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    
    return {
        "id": pr.id,
        "title": pr.title,
        "description": pr.description,
        "pr_url": pr.pr_url,
        "status": pr.status.value,
        "tests_passing": pr.tests_passing,
        "build_passing": pr.build_passing,
        "lint_passing": pr.lint_passing,
        "confidence_score": pr.confidence_score
    }

