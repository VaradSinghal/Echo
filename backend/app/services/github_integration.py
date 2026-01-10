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

    async def create_pull_request(
        self,
        repo_full_name: str,
        title: str,
        body: str,
        head: str,
        base: str = "main",
        github_token: str = None
    ) -> Dict:
        """
        Create pull request
        
        Args:
            repo_full_name: owner/repo format
            title: PR title
            body: PR body/description
            head: Source branch
            base: Target branch (default: main)
            github_token: GitHub access token
        
        Returns:
            Dictionary with PR number and URL
        """
        url = f"{self.api_url}/repos/{repo_full_name}/pulls"
        
        data = {
            "title": title,
            "body": body,
            "head": head,
            "base": base
        }
        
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
                raise Exception(f"Failed to create PR: {response.text}")
            
            pr_data = response.json()
            
            return {
                "number": pr_data["number"],
                "url": pr_data["html_url"]
            }

    async def close_issue(
        self,
        repo_full_name: str,
        issue_number: int,
        github_token: str,
        comment: Optional[str] = None
    ) -> Dict:
        """
        Close GitHub issue
        
        Args:
            repo_full_name: owner/repo format
            issue_number: Issue number
            github_token: GitHub access token
            comment: Optional comment to add when closing
        
        Returns:
            Dictionary with issue status
        """
        url = f"{self.api_url}/repos/{repo_full_name}/issues/{issue_number}"
        
        data = {
            "state": "closed"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.patch(
                url,
                json=data,
                headers={
                    "Authorization": f"token {github_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to close issue: {response.text}")
            
            # Add comment if provided
            if comment:
                await self.add_issue_comment(
                    repo_full_name=repo_full_name,
                    issue_number=issue_number,
                    comment=comment,
                    github_token=github_token
                )
            
            return response.json()

    async def add_issue_comment(
        self,
        repo_full_name: str,
        issue_number: int,
        comment: str,
        github_token: str
    ) -> Dict:
        """Add comment to issue"""
        url = f"{self.api_url}/repos/{repo_full_name}/issues/{issue_number}/comments"
        
        data = {
            "body": comment
        }
        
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
                raise Exception(f"Failed to add comment: {response.text}")
            
            return response.json()

