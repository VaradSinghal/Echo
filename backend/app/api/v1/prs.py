from fastapi import APIRouter, Depends, HTTPException
from app.db.repositories import pull_request_repo

router = APIRouter()


@router.get("/")
async def list_prs():
    """List all pull requests"""
    prs = pull_request_repo.get_all()
    return {
        "success": True,
        "prs": [
            {
                "id": pr.get("id"),
                "title": pr.get("title"),
                "pr_url": pr.get("pr_url"),
                "status": pr.get("status"),
                "confidence_score": pr.get("confidence_score", 0.0)
            }
            for pr in prs
        ]
    }


@router.get("/{pr_id}")
async def get_pr(pr_id: str):
    """Get PR details"""
    pr = pull_request_repo.get_by_id(pr_id)
    
    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")
    
    return {
        "id": pr.get("id"),
        "title": pr.get("title"),
        "description": pr.get("description"),
        "pr_url": pr.get("pr_url"),
        "status": pr.get("status"),
        "tests_passing": pr.get("tests_passing", False),
        "build_passing": pr.get("build_passing", False),
        "lint_passing": pr.get("lint_passing", False),
        "confidence_score": pr.get("confidence_score", 0.0)
    }

