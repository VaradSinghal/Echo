from fastapi import APIRouter, Depends, HTTPException
from app.services.orchestration import OrchestrationService
from pydantic import BaseModel
from typing import Optional

router = APIRouter()
orchestration_service = OrchestrationService()


class ProcessFeedbackRequest(BaseModel):
    post_id: str
    platform: str = "twitter"


@router.post("/process-feedback")
async def process_feedback(
    request: ProcessFeedbackRequest
):
    """Process social feedback through the pipeline"""
    try:
        result = await orchestration_service.process_social_feedback(
            request.post_id,
            request.platform
        )
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ClusterAndSynthesizeRequest(BaseModel):
    feedback_ids: list


@router.post("/cluster-synthesize")
async def cluster_and_synthesize(
    request: ClusterAndSynthesizeRequest
):
    """Cluster feedback and synthesize issues"""
    try:
        result = await orchestration_service.cluster_and_synthesize(
            request.feedback_ids
        )
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class CreateIssueRequest(BaseModel):
    cluster_id: str
    repo_full_name: str
    github_token: str


@router.post("/create-issue")
async def create_issue(
    request: CreateIssueRequest
):
    """Create GitHub issue (requires approval)"""
    try:
        orchestration_service.set_github_token(request.github_token)
        result = await orchestration_service.create_github_issue(
            request.cluster_id,
            request.repo_full_name
        )
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class GeneratePRRequest(BaseModel):
    cluster_id: str
    repo_url: str
    github_token: str


@router.post("/generate-pr")
async def generate_pr(
    request: GeneratePRRequest
):
    """Generate code and create PR"""
    try:
        orchestration_service.set_github_token(request.github_token)
        result = await orchestration_service.generate_and_verify_code(
            request.cluster_id,
            request.repo_url
        )
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ProcessTopFeedbackRequest(BaseModel):
    repo_full_name: str
    github_token: str
    min_likes: int = 1
    max_feedback: int = 1


@router.post("/process-top-feedback")
async def process_top_feedback(
    request: ProcessTopFeedbackRequest
):
    """Process top liked feedback into a PR"""
    try:
        result = await orchestration_service.process_top_feedback_to_pr(
            repo_full_name=request.repo_full_name,
            github_token=request.github_token,
            min_likes=request.min_likes,
            max_feedback=request.max_feedback
        )
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

