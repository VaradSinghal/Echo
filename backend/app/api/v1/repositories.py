from fastapi import APIRouter, HTTPException, Depends, Cookie
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import httpx
from app.db.repositories import (
    repository_analysis_repo,
    github_issue_repo,
    pull_request_repo,
    feedback_cluster_repo,
    social_feedback_repo
)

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
    token: str = Depends(get_github_token)
):
    """Connect a repository to Echo"""
    repo_full_name = request.repo_full_name
    
    # Verify user has access to this repo via GitHub API
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.github.com/repos/{repo_full_name}",
                headers={
                    "Authorization": f"token {token}",
                    "Accept": "application/vnd.github.v3+json",
                },
            )
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Repository not found or access denied")
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Failed to verify repository access")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error verifying repository: {str(e)}")
    
    # Store repository connection by creating/updating repository analysis
    # This serves as the connection record
    existing_analysis = repository_analysis_repo.get_by_repo(repo_full_name)
    
    if not existing_analysis:
        # Create a basic repository analysis entry
        repo_data = {
            "repo_full_name": repo_full_name,
            "repo_url": f"https://github.com/{repo_full_name}",
            "default_branch": "main",  # Will be updated during analysis
            "analyzed_at": datetime.utcnow(),
            "analysis_version": "1.0",
            "connected_at": datetime.utcnow(),
        }
        repository_analysis_repo.create(repo_data)
    else:
        # Update existing analysis with connection timestamp
        repository_analysis_repo.update(existing_analysis.get("id"), {
            "connected_at": datetime.utcnow()
        })
    
    # TODO: Trigger repository analysis asynchronously
    
    return {
        "success": True,
        "repo_full_name": repo_full_name,
        "message": "Repository connected successfully"
    }


@router.get("")
async def list_connected_repositories(
    token: str = Depends(get_github_token)
):
    """List repositories connected to Echo"""
    # Get all repository analyses (these represent connected repositories)
    all_analyses = repository_analysis_repo.get_all()
    
    # Also get repos from issues and PRs (for backwards compatibility)
    all_issues = github_issue_repo.get_all()
    all_prs = pull_request_repo.get_all()
    
    # Extract unique repo names
    repo_names = set()
    for analysis in all_analyses:
        repo_names.add(analysis.get("repo_full_name"))
    for issue in all_issues:
        repo_names.add(issue.get("repo_full_name"))
    for pr in all_prs:
        repo_names.add(pr.get("repo_full_name"))
    
    repositories = []
    for repo_name in repo_names:
        try:
            # Get stats for this repo
            issues = github_issue_repo.get_by_repo(repo_name)
            prs = pull_request_repo.get_by_repo(repo_name)
            analysis = repository_analysis_repo.get_by_repo(repo_name)
            
            repositories.append({
                "full_name": repo_name,
                "issues_count": len(issues),
                "prs_count": len(prs),
                "analyzed": analysis is not None,
                "last_activity": _get_last_activity_date(issues, prs)
            })
        except Exception as e:
            # Skip repos that cause errors (e.g., index issues)
            print(f"Warning: Error processing repo {repo_name}: {e}")
            continue
    
    # Sort by last activity (most recent first)
    repositories.sort(key=lambda x: x["last_activity"] or "", reverse=True)
    
    return {
        "repositories": repositories
    }


@router.get("/{repo_full_name}/activity")
async def get_repository_activity(
    repo_full_name: str,
    token: str = Depends(get_github_token)
):
    """
    Get all activity for a repository including:
    - Issues created by Echo
    - Pull Requests created by Echo
    - Feedback clusters
    - Social feedback
    - Current stages/status
    - Repository analysis
    """
    # Decode repo name (URL encoded)
    from urllib.parse import unquote
    repo_full_name = unquote(repo_full_name)
    
    # Get all data for this repository
    issues = github_issue_repo.get_by_repo(repo_full_name)
    prs = pull_request_repo.get_by_repo(repo_full_name)
    analysis = repository_analysis_repo.get_by_repo(repo_full_name)
    
    # Get clusters related to this repo's issues
    cluster_ids = set()
    for issue in issues:
        if issue.get("cluster_id"):
            cluster_ids.add(issue.get("cluster_id"))
    
    clusters = []
    for cluster_id in cluster_ids:
        cluster = feedback_cluster_repo.get_by_id(cluster_id)
        if cluster:
            clusters.append(cluster)
    
    # Get feedback for these clusters
    feedback_ids = set()
    for cluster in clusters:
        for fid in cluster.get("feedback_ids", []):
            feedback_ids.add(fid)
    
    feedback_list = []
    for fid in feedback_ids:
        feedback = social_feedback_repo.get_by_id(fid)
        if feedback:
            feedback_list.append(feedback)
    
    # Build activity timeline
    activity = _build_activity_timeline(issues, prs, clusters, feedback_list)
    
    # Get current stages
    stages = _get_repository_stages(issues, prs, clusters)
    
    return {
        "repo_full_name": repo_full_name,
        "analysis": analysis,
        "issues": issues,
        "pull_requests": prs,
        "clusters": clusters,
        "feedback": feedback_list,
        "activity_timeline": activity,
        "stages": stages,
        "statistics": {
            "total_issues": len(issues),
            "total_prs": len(prs),
            "total_clusters": len(clusters),
            "total_feedback": len(feedback_list),
            "open_issues": len([i for i in issues if i.get("status") != "closed"]),
            "open_prs": len([p for p in prs if p.get("status") not in ["merged", "closed"]]),
            "pending_clusters": len([c for c in clusters if c.get("status") == "pending"]),
        }
    }


def _get_last_activity_date(issues: List[Dict], prs: List[Dict]) -> Optional[str]:
    """Get the most recent activity date"""
    dates = []
    for issue in issues:
        if issue.get("created_at"):
            dates.append(issue.get("created_at"))
        if issue.get("updated_at"):
            dates.append(issue.get("updated_at"))
    for pr in prs:
        if pr.get("created_at"):
            dates.append(pr.get("created_at"))
        if pr.get("updated_at"):
            dates.append(pr.get("updated_at"))
    
    if dates:
        # Convert to datetime if string, then get max
        try:
            date_objs = []
            for d in dates:
                if isinstance(d, str):
                    # Handle various date formats
                    try:
                        if 'T' in d:
                            date_objs.append(datetime.fromisoformat(d.replace('Z', '+00:00')))
                        else:
                            date_objs.append(datetime.fromisoformat(d))
                    except:
                        # Try parsing as timestamp
                        try:
                            date_objs.append(datetime.fromtimestamp(float(d)))
                        except:
                            pass
                elif isinstance(d, datetime):
                    date_objs.append(d)
            if date_objs:
                return max(date_objs).isoformat()
        except Exception as e:
            print(f"Error parsing dates: {e}")
            pass
    return None


def _build_activity_timeline(
    issues: List[Dict],
    prs: List[Dict],
    clusters: List[Dict],
    feedback: List[Dict]
) -> List[Dict[str, Any]]:
    """Build a chronological activity timeline"""
    timeline = []
    
    # Add feedback
    for f in feedback:
        timeline.append({
            "type": "feedback",
            "id": f.get("id"),
            "timestamp": f.get("created_at"),
            "data": {
                "text": f.get("text", "")[:100],
                "author": f.get("author_username"),
                "likes": f.get("likes", 0),
                "platform": f.get("platform")
            }
        })
    
    # Add clusters
    for c in clusters:
        timeline.append({
            "type": "cluster",
            "id": c.get("id"),
            "timestamp": c.get("created_at"),
            "data": {
                "status": c.get("status"),
                "feedback_count": len(c.get("feedback_ids", [])),
                "issue_title": c.get("issue_title")
            }
        })
    
    # Add issues
    for i in issues:
        timeline.append({
            "type": "issue",
            "id": i.get("id"),
            "timestamp": i.get("created_at"),
            "data": {
                "title": i.get("title"),
                "number": i.get("issue_number"),
                "url": i.get("issue_url"),
                "status": i.get("status")
            }
        })
    
    # Add PRs
    for p in prs:
        timeline.append({
            "type": "pr",
            "id": p.get("id"),
            "timestamp": p.get("created_at"),
            "data": {
                "title": p.get("title"),
                "number": p.get("pr_number"),
                "url": p.get("pr_url"),
                "status": p.get("status"),
                "confidence": p.get("confidence_score", 0)
            }
        })
    
    # Sort by timestamp (most recent first)
    timeline.sort(key=lambda x: x.get("timestamp") or "", reverse=True)
    
    return timeline


def _get_repository_stages(
    issues: List[Dict],
    prs: List[Dict],
    clusters: List[Dict]
) -> Dict[str, Any]:
    """Get current pipeline stages and their status"""
    stages = {
        "feedback_collection": {
            "status": "active" if clusters else "idle",
            "count": sum(len(c.get("feedback_ids", [])) for c in clusters)
        },
        "clustering": {
            "status": "active" if any(c.get("status") == "pending" for c in clusters) else "idle",
            "count": len([c for c in clusters if c.get("status") == "pending"])
        },
        "issue_synthesis": {
            "status": "active" if any(c.get("status") == "issue_synthesized" for c in clusters) else "idle",
            "count": len([c for c in clusters if c.get("status") == "issue_synthesized"])
        },
        "issue_creation": {
            "status": "active" if any(i.get("status") == "created" for i in issues) else "idle",
            "count": len([i for i in issues if i.get("status") == "created"])
        },
        "code_generation": {
            "status": "active" if any(c.get("status") == "code_generated" for c in clusters) else "idle",
            "count": len([c for c in clusters if c.get("status") == "code_generated"])
        },
        "pr_creation": {
            "status": "active" if any(p.get("status") == "pr_created" for p in prs) else "idle",
            "count": len([p for p in prs if p.get("status") == "pr_created"])
        }
    }
    
    return stages

