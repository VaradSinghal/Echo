from fastapi import APIRouter, HTTPException, Depends, Cookie
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db.database import get_db
from app.models.repository_analysis import RepositoryAnalysis
from typing import Optional

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


class ConnectRepositoryRequest(BaseModel):
    repo_full_name: str


@router.post("")
async def connect_repository(
    request: ConnectRepositoryRequest,
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """Connect a repository to Echo"""
    # TODO: Verify user has access to this repo
    # TODO: Store repository connection in database
    # TODO: Trigger repository analysis
    
    return {
        "success": True,
        "repo_full_name": request.repo_full_name,
        "message": "Repository connected successfully"
    }


@router.get("")
async def list_connected_repositories(
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """List repositories connected to Echo"""
    # TODO: Fetch from database
    return {
        "repositories": []
    }

