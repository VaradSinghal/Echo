"""
Multi-Platform API Routes
Endpoints for Reddit, LinkedIn, and Manual feedback ingestion
"""
from fastapi import APIRouter, HTTPException, Depends, Cookie, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.enums import Platform
from app.services.reddit_ingestion import reddit_service
from app.services.linkedin_ingestion import linkedin_service
from app.services.manual_ingestion import manual_service
from app.services.embedding import EmbeddingService
from app.db.repositories import social_feedback_repo

router = APIRouter()


def get_github_token(github_token: Optional[str] = Cookie(None)) -> str:
    """Dependency to get GitHub token from cookie"""
    if not github_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return github_token


# === Request Models ===

class RedditMonitorRequest(BaseModel):
    post_url: str = Field(..., description="Reddit post URL to monitor")
    repo_full_name: str = Field(..., description="Repository to associate feedback with")
    limit: int = Field(50, ge=1, le=200, description="Maximum comments to fetch")
    min_score: int = Field(1, ge=0, description="Minimum comment score threshold")


class RedditSearchRequest(BaseModel):
    subreddit: str = Field(..., description="Subreddit name (without r/)")
    query: str = Field(..., description="Search query")
    repo_full_name: str = Field(..., description="Repository to associate feedback with")
    limit: int = Field(25, ge=1, le=100)
    time_filter: str = Field("week", description="Time filter: hour, day, week, month, year, all")


class LinkedInMonitorRequest(BaseModel):
    post_url: str = Field(..., description="LinkedIn post URL to monitor")
    repo_full_name: str = Field(..., description="Repository to associate feedback with")
    limit: int = Field(50, ge=1, le=100)
    use_selenium: bool = Field(True, description="Use Selenium for better scraping")


class ManualFeedbackRequest(BaseModel):
    text: str = Field(..., min_length=5, description="Feedback text")
    repo_full_name: str = Field(..., description="Repository to associate with")
    author: Optional[str] = Field(None, description="Author name")
    source: Optional[str] = Field(None, description="Source of feedback (email, discord, etc)")
    image_urls: Optional[List[str]] = Field(None, description="Screenshot/image URLs")


class BatchFeedbackRequest(BaseModel):
    feedbacks: List[ManualFeedbackRequest]
    generate_embeddings: bool = Field(True, description="Generate embeddings for all")


# === Platform Status Endpoint ===

@router.get("/supported")
async def get_supported_platforms():
    """
    Get list of supported platforms and their status
    """
    return {
        "platforms": [
            {
                "id": Platform.REDDIT.value,
                "name": "Reddit",
                "status": "available" if reddit_service.reddit else "not_configured",
                "description": "Monitor Reddit posts and comments using PRAW",
                "requires_auth": True,
                "auth_configured": bool(reddit_service.reddit),
            },
            {
                "id": Platform.LINKEDIN.value,
                "name": "LinkedIn",
                "status": "available",
                "description": "Scrape LinkedIn posts (limited, best-effort)",
                "requires_auth": False,
                "auth_configured": False,
                "note": "Web scraping may be blocked. Use manual input as fallback.",
            },
            {
                "id": Platform.MANUAL.value,
                "name": "Manual Input",
                "status": "available",
                "description": "Direct feedback submission without API",
                "requires_auth": False,
                "auth_configured": True,
            },
            {
                "id": Platform.TWITTER.value,
                "name": "Twitter/X",
                "status": "not_configured",
                "description": "Twitter API integration (requires API keys)",
                "requires_auth": True,
                "auth_configured": False,
            },
        ]
    }


# === Reddit Endpoints ===

@router.post("/reddit/monitor")
async def monitor_reddit_post(
    request: RedditMonitorRequest,
    background_tasks: BackgroundTasks,
    token: str = Depends(get_github_token)
):
    """
    Monitor a Reddit post and ingest comments as feedback
    """
    if not reddit_service.reddit:
        raise HTTPException(
            status_code=503,
            detail="Reddit API not configured. Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env"
        )
    
    # Extract post ID for validation
    post_id = reddit_service.extract_post_id(request.post_url)
    if not post_id:
        raise HTTPException(status_code=400, detail="Invalid Reddit URL")
    
    # Ingest comments
    saved_feedback = reddit_service.ingest_post_comments(
        post_url_or_id=request.post_url,
        repo_full_name=request.repo_full_name,
        limit=request.limit,
        min_score=request.min_score
    )
    
    # Generate embeddings in background
    if saved_feedback:
        background_tasks.add_task(
            generate_embeddings_batch,
            [f["id"] for f in saved_feedback]
        )
    
    return {
        "status": "success",
        "post_id": post_id,
        "comments_ingested": len(saved_feedback),
        "feedback_ids": [f.get("id") for f in saved_feedback]
    }


@router.post("/reddit/search")
async def search_reddit(
    request: RedditSearchRequest,
    token: str = Depends(get_github_token)
):
    """
    Search a subreddit for posts and return results
    """
    if not reddit_service.reddit:
        raise HTTPException(status_code=503, detail="Reddit API not configured")
    
    posts = reddit_service.search_subreddit(
        subreddit_name=request.subreddit,
        query=request.query,
        limit=request.limit,
        time_filter=request.time_filter
    )
    
    return {
        "status": "success",
        "subreddit": request.subreddit,
        "query": request.query,
        "posts": posts
    }


# === LinkedIn Endpoints ===

@router.post("/linkedin/monitor")
async def monitor_linkedin_post(
    request: LinkedInMonitorRequest,
    background_tasks: BackgroundTasks,
    token: str = Depends(get_github_token)
):
    """
    Monitor a LinkedIn post and ingest comments as feedback.
    Note: LinkedIn scraping may be limited or blocked.
    """
    post_id = linkedin_service.extract_post_id(request.post_url)
    if not post_id:
        raise HTTPException(status_code=400, detail="Invalid LinkedIn URL")
    
    saved_feedback = await linkedin_service.ingest_post_comments(
        post_url=request.post_url,
        repo_full_name=request.repo_full_name,
        limit=request.limit,
        use_selenium=request.use_selenium
    )
    
    # Generate embeddings in background
    if saved_feedback:
        background_tasks.add_task(
            generate_embeddings_batch,
            [f["id"] for f in saved_feedback]
        )
    
    if not saved_feedback:
        return {
            "status": "warning",
            "message": "No comments found. LinkedIn scraping may be blocked. Try manual input instead.",
            "post_id": post_id,
            "comments_ingested": 0
        }
    
    return {
        "status": "success",
        "post_id": post_id,
        "comments_ingested": len(saved_feedback),
        "feedback_ids": [f.get("id") for f in saved_feedback]
    }


# === Manual Input Endpoints ===

@router.post("/manual/submit")
async def submit_manual_feedback(
    request: ManualFeedbackRequest,
    token: str = Depends(get_github_token)
):
    """
    Submit manual feedback directly (no external API required)
    """
    try:
        saved = manual_service.submit_feedback(
            text=request.text,
            repo_full_name=request.repo_full_name,
            author=request.author,
            source=request.source or "manual_input",
            image_urls=request.image_urls,
            generate_embedding=True
        )
        
        return {
            "status": "success",
            "feedback_id": saved.get("id"),
            "priority_score": saved.get("priority_score"),
            "has_embedding": saved.get("has_embedding", False)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/manual/batch")
async def submit_batch_feedback(
    request: BatchFeedbackRequest,
    background_tasks: BackgroundTasks,
    token: str = Depends(get_github_token)
):
    """
    Submit multiple feedback items in batch
    """
    feedbacks = [
        {
            "text": f.text,
            "author": f.author,
            "source": f.source,
            "image_urls": f.image_urls
        }
        for f in request.feedbacks
    ]
    
    # Use first repo_full_name for batch
    repo_full_name = request.feedbacks[0].repo_full_name if request.feedbacks else ""
    
    saved = manual_service.submit_batch(
        feedbacks=feedbacks,
        repo_full_name=repo_full_name,
        generate_embeddings=request.generate_embeddings
    )
    
    return {
        "status": "success",
        "submitted_count": len(saved),
        "feedback_ids": [f.get("id") for f in saved]
    }


# === Feedback Listing by Platform ===

@router.get("/feedback/{platform}")
async def list_feedback_by_platform(
    platform: str,
    limit: int = 50,
    token: str = Depends(get_github_token)
):
    """
    List feedback filtered by platform
    """
    valid_platforms = [p.value for p in Platform]
    if platform not in valid_platforms:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid platform. Must be one of: {valid_platforms}"
        )
    
    feedback = social_feedback_repo.get_by_platform(platform, limit=limit)
    
    return {
        "platform": platform,
        "count": len(feedback),
        "feedback": [
            {
                "id": f.get("id"),
                "text": f.get("text"),
                "author": f.get("author_username"),
                "likes": f.get("likes", 0),
                "priority_score": f.get("priority_score", 0),
                "status": f.get("status"),
                "source_url": f.get("source_url"),
                "created_at": f.get("created_at").isoformat() if f.get("created_at") else None
            }
            for f in feedback
        ]
    }


# === Helper Functions ===

async def generate_embeddings_batch(feedback_ids: List[str]):
    """Background task to generate embeddings for feedback"""
    try:
        embedding_service = EmbeddingService()
        for feedback_id in feedback_ids:
            feedback = social_feedback_repo.get_by_id(feedback_id)
            if feedback and feedback.get("text") and not feedback.get("has_embedding"):
                embedding = embedding_service.generate_embedding(feedback["text"])
                if embedding:
                    social_feedback_repo.update(feedback_id, {
                        "embedding": embedding,
                        "has_embedding": True
                    })
    except Exception as e:
        print(f"⚠ Background embedding generation failed: {e}")
