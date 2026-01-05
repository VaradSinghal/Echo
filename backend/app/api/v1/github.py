from fastapi import APIRouter, HTTPException, Depends, Cookie
from sqlalchemy.orm import Session
from app.db.database import get_db
import httpx
from typing import Optional

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


@router.get("/user")
async def get_user_info(
    token: str = Depends(get_github_token)
):
    """Get authenticated GitHub user information"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json",
            },
        )

        if response.status_code != 200:
            raise HTTPException(
                status_code=response.status_code,
                detail="Failed to fetch user info"
            )

        user_data = response.json()
        return {
            "login": user_data.get("login"),
            "name": user_data.get("name"),
            "avatar_url": user_data.get("avatar_url"),
            "email": user_data.get("email"),
            "bio": user_data.get("bio"),
        }


@router.get("/repositories")
async def list_repositories(
    token: str = Depends(get_github_token),
    db: Session = Depends(get_db)
):
    """List user's GitHub repositories"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://api.github.com/user/repos",
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github.v3+json",
            },
            params={
                "per_page": 100,
                "sort": "updated",
                "direction": "desc",
            },
        )

        if response.status_code != 200:
            raise HTTPException(
                status_code=response.status_code,
                detail="Failed to fetch repositories"
            )

        repos = response.json()
        return {
            "repositories": [
                {
                    "id": repo["id"],
                    "full_name": repo["full_name"],
                    "description": repo.get("description"),
                    "private": repo["private"],
                    "language": repo.get("language"),
                    "stargazers_count": repo["stargazers_count"],
                    "default_branch": repo["default_branch"],
                }
                for repo in repos
            ]
        }
