from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.services.clustering import ClusteringService
from app.services.issue_synthesis import IssueSynthesisService
from app.models.feedback_cluster import FeedbackCluster
from app.models.social_feedback import SocialFeedback
from pydantic import BaseModel
from typing import List

router = APIRouter()
clustering_service = ClusteringService()
issue_synthesis_service = IssueSynthesisService()


class ClusterFeedbackRequest(BaseModel):
    feedback_ids: List[str]


@router.post("/cluster")
async def cluster_feedback(
    request: ClusterFeedbackRequest,
    db: Session = Depends(get_db)
):
    """Cluster feedback and synthesize issues"""
    try:
        feedback_list = db.query(SocialFeedback).filter(
            SocialFeedback.id.in_(request.feedback_ids)
        ).all()
        
        clusters = await clustering_service.cluster_feedback(feedback_list, db)
        
        # Synthesize issues
        synthesized = []
        for cluster in clusters:
            cluster_feedback = db.query(SocialFeedback).filter(
                SocialFeedback.id.in_(cluster.feedback_ids)
            ).all()
            
            cluster = await issue_synthesis_service.synthesize_issue(
                cluster,
                cluster_feedback,
                db
            )
            
            synthesized.append({
                "id": cluster.id,
                "issue_title": cluster.issue_title,
                "issue_description": cluster.issue_description,
                "status": cluster.status.value
            })
        
        return {"success": True, "clusters": synthesized}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{cluster_id}")
async def get_cluster(
    cluster_id: str,
    db: Session = Depends(get_db)
):
    """Get cluster details"""
    cluster = db.query(FeedbackCluster).filter(
        FeedbackCluster.id == cluster_id
    ).first()
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    return {
        "id": cluster.id,
        "issue_title": cluster.issue_title,
        "issue_description": cluster.issue_description,
        "status": cluster.status.value,
        "developer_approved": cluster.developer_approved
    }


@router.post("/{cluster_id}/approve")
async def approve_cluster(
    cluster_id: str,
    db: Session = Depends(get_db)
):
    """Approve cluster for issue creation"""
    cluster = db.query(FeedbackCluster).filter(
        FeedbackCluster.id == cluster_id
    ).first()
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    cluster.developer_approved = True
    db.commit()
    
    return {"success": True, "message": "Cluster approved"}

