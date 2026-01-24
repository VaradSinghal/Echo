from fastapi import APIRouter
from app.api.v1 import auth, github, repositories, social, issues, pull_requests, platforms

router = APIRouter()

# Include all route modules
router.include_router(auth.router, prefix="/oauth", tags=["oauth"])
router.include_router(github.router, prefix="/github", tags=["github"])
router.include_router(repositories.router, prefix="/repositories", tags=["repositories"])
router.include_router(social.router, prefix="/social", tags=["social"])
router.include_router(platforms.router, prefix="/platforms", tags=["platforms"])
router.include_router(issues.router, prefix="/issues", tags=["issues"])
router.include_router(pull_requests.router, prefix="/pull-requests", tags=["pull-requests"])

