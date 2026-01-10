from fastapi import APIRouter, Depends, HTTPException
from app.services.clustering import ClusteringService
from app.services.issue_synthesis import IssueSynthesisService
from app.db.repositories import feedback_cluster_repo, social_feedback_repo
from pydantic import BaseModel
from typing import List

router = APIRouter()
clustering_service = ClusteringService()
issue_synthesis_service = IssueSynthesisService()


class ClusterFeedbackRequest(BaseModel):
    feedback_ids: List[str]


@router.post("/cluster")
async def cluster_feedback(
    request: ClusterFeedbackRequest
):
    """Cluster feedback and synthesize issues"""
    try:
        feedback_list = []
        for feedback_id in request.feedback_ids:
            feedback = social_feedback_repo.get_by_id(feedback_id)
            if feedback:
                feedback_list.append(feedback)
        
        clusters = await clustering_service.cluster_feedback(feedback_list)
        
        # Synthesize issues
        synthesized = []
        for cluster in clusters:
            cluster_feedback = []
            for feedback_id in cluster.get("feedback_ids", []):
                feedback = social_feedback_repo.get_by_id(feedback_id)
                if feedback:
                    cluster_feedback.append(feedback)
            
            cluster = await issue_synthesis_service.synthesize_issue(
                cluster,
                cluster_feedback
            )
            
            synthesized.append({
                "id": cluster.get("id"),
                "issue_title": cluster.get("issue_title"),
                "issue_description": cluster.get("issue_description"),
                "status": cluster.get("status")
            })
        
        return {"success": True, "clusters": synthesized}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{cluster_id}")
async def get_cluster(
    cluster_id: str
):
    """Get cluster details"""
    cluster = feedback_cluster_repo.get_by_id(cluster_id)
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    return {
        "id": cluster.get("id"),
        "issue_title": cluster.get("issue_title"),
        "issue_description": cluster.get("issue_description"),
        "status": cluster.get("status"),
        "developer_approved": cluster.get("developer_approved", False)
    }


@router.post("/{cluster_id}/approve")
async def approve_cluster(
    cluster_id: str
):
    """Approve cluster for issue creation"""
    cluster = feedback_cluster_repo.get_by_id(cluster_id)
    
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    feedback_cluster_repo.update(cluster_id, {
        "developer_approved": True
    })
    
    return {"success": True, "message": "Cluster approved"}

