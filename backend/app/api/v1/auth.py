from fastapi import APIRouter, HTTPException, Response, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.config import settings
import httpx
import secrets
from urllib.parse import urlencode

router = APIRouter()

# Store state temporarily (in production, use Redis)
oauth_states = {}


@router.get("/github/authorize")
async def github_authorize():
    """Initiate GitHub OAuth flow"""
    state = secrets.token_urlsafe(32)
    oauth_states[state] = True

    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.GITHUB_REDIRECT_URI,
        "scope": "repo,user:email",
        "state": state,
    }

    auth_url = f"https://github.com/login/oauth/authorize?{urlencode(params)}"
    return RedirectResponse(url=auth_url)


@router.get("/github/callback")
async def github_callback(
    code: str,
    state: str,
    response: Response,
    db: Session = Depends(get_db)
):
    """Handle GitHub OAuth callback"""
    # Verify state
    if state not in oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    del oauth_states[state]

    # Exchange code for access token
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
            },
            headers={"Accept": "application/json"},
        )

        if token_response.status_code != 200:
            raise HTTPException(
                status_code=400, detail="Failed to exchange code for token"
            )

        token_data = token_response.json()
        access_token = token_data.get("access_token")

        if not access_token:
            raise HTTPException(status_code=400, detail="No access token received")

        # Get user info
        user_response = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"token {access_token}"},
        )

        if user_response.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to get user info")

        user_data = user_response.json()

        # TODO: Store user and token in database
        # Redirect to frontend repo selection with token in cookie
        frontend_url = f"{settings.FRONTEND_URL}/repos/select"
        redirect_response = RedirectResponse(url=frontend_url)
        redirect_response.set_cookie(
            key="github_token",
            value=access_token,
            httponly=True,
            secure=False,  # Set to True in production with HTTPS
            samesite="lax",
            max_age=3600 * 24 * 30,  # 30 days
        )
        return redirect_response

