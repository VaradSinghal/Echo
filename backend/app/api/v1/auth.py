from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import RedirectResponse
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
    code: str = None,
    state: str = None,
    error: str = None,
    error_description: str = None
):
    """Handle GitHub OAuth callback"""
    # Handle OAuth errors
    if error:
        error_url = f"{settings.FRONTEND_URL}/?error={error}"
        if error_description:
            error_url += f"&error_description={error_description}"
        return RedirectResponse(url=error_url)
    
    # Validate required parameters
    if not code or not state:
        error_url = f"{settings.FRONTEND_URL}/?error=missing_parameters"
        return RedirectResponse(url=error_url)
    
    # Verify state
    if state not in oauth_states:
        error_url = f"{settings.FRONTEND_URL}/?error=invalid_state"
        return RedirectResponse(url=error_url)
    del oauth_states[state]

    try:
        # Exchange code for access token
        async with httpx.AsyncClient(timeout=30.0) as client:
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
                error_text = token_response.text
                print(f"GitHub token exchange failed: {token_response.status_code} - {error_text}")
                error_url = f"{settings.FRONTEND_URL}/?error=token_exchange_failed"
                return RedirectResponse(url=error_url)

            token_data = token_response.json()
            
            # Check for error in response
            if "error" in token_data:
                error_msg = token_data.get("error_description", token_data.get("error", "Unknown error"))
                print(f"GitHub OAuth error: {error_msg}")
                error_url = f"{settings.FRONTEND_URL}/?error={token_data['error']}"
                return RedirectResponse(url=error_url)
            
            access_token = token_data.get("access_token")

            if not access_token:
                print("No access token in GitHub response")
                error_url = f"{settings.FRONTEND_URL}/?error=no_token"
                return RedirectResponse(url=error_url)

            # Get user info to verify token
            user_response = await client.get(
                "https://api.github.com/user",
                headers={"Authorization": f"token {access_token}"},
                timeout=30.0
            )

            if user_response.status_code != 200:
                print(f"Failed to get user info: {user_response.status_code} - {user_response.text}")
                error_url = f"{settings.FRONTEND_URL}/?error=user_info_failed"
                return RedirectResponse(url=error_url)

            user_data = user_response.json()
            print(f"✓ Successfully authenticated user: {user_data.get('login')}")

            # Redirect to frontend repo selection with token in cookie
            frontend_url = f"{settings.FRONTEND_URL}/repos/select"
            redirect_response = RedirectResponse(url=frontend_url, status_code=302)
            redirect_response.set_cookie(
                key="github_token",
                value=access_token,
                httponly=True,
                secure=False,  # Set to True in production with HTTPS
                samesite="lax",
                max_age=3600 * 24 * 30,  # 30 days
                path="/",
                domain=None,  # Let browser set domain
            )
            return redirect_response
            
    except httpx.TimeoutException:
        print("Timeout during GitHub OAuth")
        error_url = f"{settings.FRONTEND_URL}/?error=timeout"
        return RedirectResponse(url=error_url)
    except Exception as e:
        print(f"Error during GitHub OAuth callback: {e}")
        import traceback
        traceback.print_exc()
        error_url = f"{settings.FRONTEND_URL}/?error=server_error"
        return RedirectResponse(url=error_url)

