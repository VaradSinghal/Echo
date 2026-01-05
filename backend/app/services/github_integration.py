"""
GitHub Integration Service
Handles GitHub API operations
"""
import httpx
from typing import Dict, List, Optional
from app.core.config import settings


class GitHubIntegrationService:
    def __init__(self):
        self.api_url = settings.GITHUB_API_URL if hasattr(settings, 'GITHUB_API_URL') else "https://api.github.com"

    async def create_issue(
        self,
        repo_full_name: str,
        title: str,
        body: str,
        github_token: str,
        labels: Optional[List[str]] = None
    ) -> Dict:
        """
        Create GitHub issue
        
        Args:
            repo_full_name: owner/repo format
            title: Issue title
            body: Issue body
            github_token: GitHub access token
            labels: Optional list of labels
        
        Returns:
            Dictionary with issue number and URL
        """
        url = f"{self.api_url}/repos/{repo_full_name}/issues"
        
        data = {
            "title": title,
            "body": body
        }
        
        if labels:
            data["labels"] = labels
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=data,
                headers={
                    "Authorization": f"token {github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
            )
            
            if response.status_code != 201:
                raise Exception(f"Failed to create issue: {response.text}")
            
            issue_data = response.json()
            
            return {
                "number": issue_data["number"],
                "url": issue_data["html_url"]
            }

    async def get_repository(self, repo_full_name: str, github_token: str) -> Dict:
        """Get repository information"""
        url = f"{self.api_url}/repos/{repo_full_name}"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                headers={
                    "Authorization": f"token {github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to get repository: {response.text}")
            
            return response.json()

