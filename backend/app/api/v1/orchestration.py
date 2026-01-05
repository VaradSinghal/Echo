from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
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
    request: ProcessFeedbackRequest,
    db: Session = Depends(get_db)
):
    """Process social feedback through the pipeline"""
    try:
        result = await orchestration_service.process_social_feedback(
            request.post_id,
            request.platform,
            db
        )
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ClusterAndSynthesizeRequest(BaseModel):
    feedback_ids: list


@router.post("/cluster-synthesize")
async def cluster_and_synthesize(
    request: ClusterAndSynthesizeRequest,
    db: Session = Depends(get_db)
):
    """Cluster feedback and synthesize issues"""
    try:
        result = await orchestration_service.cluster_and_synthesize(
            request.feedback_ids,
            db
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
    request: CreateIssueRequest,
    db: Session = Depends(get_db)
):
    """Create GitHub issue (requires approval)"""
    try:
        orchestration_service.set_github_token(request.github_token)
        result = await orchestration_service.create_github_issue(
            request.cluster_id,
            request.repo_full_name,
            db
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
    request: GeneratePRRequest,
    db: Session = Depends(get_db)
):
    """Generate code and create PR"""
    try:
        orchestration_service.set_github_token(request.github_token)
        result = await orchestration_service.generate_and_verify_code(
            request.cluster_id,
            request.repo_url,
            db
        )
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

