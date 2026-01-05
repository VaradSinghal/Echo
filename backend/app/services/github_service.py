"""
GitHub Integration Service
Handles OAuth, issue creation, and PR management
"""
from typing import Optional, Dict
from github import Github
from github.GithubException import GithubException
from app.core.config import settings
import subprocess
import os


class GitHubService:
    def __init__(self, access_token: Optional[str] = None):
        self.access_token = access_token or settings.GITHUB_CLIENT_SECRET
        self.github = Github(self.access_token) if self.access_token else None
    
    def get_authenticated_user(self) -> Optional[Dict]:
        """Get authenticated GitHub user info"""
        if not self.github:
            return None
        
        try:
            user = self.github.get_user()
            return {
                "login": user.login,
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "avatar_url": user.avatar_url
            }
        except GithubException as e:
            raise RuntimeError(f"GitHub authentication error: {str(e)}")
    
    def create_issue(
        self,
        repo_full_name: str,
        title: str,
        body: str,
        labels: Optional[list] = None
    ) -> Dict:
        """
        Create a GitHub issue
        
        Args:
            repo_full_name: owner/repo format
            title: Issue title
            body: Issue body
            labels: Optional list of labels
            
        Returns:
            Dict with issue number and URL
        """
        if not self.github:
            raise RuntimeError("GitHub client not authenticated")
        
        try:
            repo = self.github.get_repo(repo_full_name)
            issue = repo.create_issue(
                title=title,
                body=body,
                labels=labels or []
            )
            
            return {
                "issue_number": issue.number,
                "issue_url": issue.html_url,
                "id": str(issue.id)
            }
        except GithubException as e:
            raise RuntimeError(f"Error creating GitHub issue: {str(e)}")
    
    def create_branch(
        self,
        repo_full_name: str,
        branch_name: str,
        base_branch: str = "main"
    ) -> bool:
        """
        Create a new branch in the repository
        
        Args:
            repo_full_name: owner/repo format
            branch_name: Name of new branch
            base_branch: Base branch to branch from
            
        Returns:
            True if successful
        """
        if not self.github:
            raise RuntimeError("GitHub client not authenticated")
        
        try:
            repo = self.github.get_repo(repo_full_name)
            base_ref = repo.get_git_ref(f"heads/{base_branch}")
            base_sha = base_ref.object.sha
            
            repo.create_git_ref(
                ref=f"refs/heads/{branch_name}",
                sha=base_sha
            )
            
            return True
        except GithubException as e:
            if "already exists" in str(e).lower():
                return True  # Branch already exists, that's okay
            raise RuntimeError(f"Error creating branch: {str(e)}")
    
    def create_pull_request(
        self,
        repo_full_name: str,
        title: str,
        body: str,
        head_branch: str,
        base_branch: str = "main"
    ) -> Dict:
        """
        Create a pull request
        
        Args:
            repo_full_name: owner/repo format
            title: PR title
            body: PR body
            head_branch: Branch with changes
            base_branch: Base branch to merge into
            
        Returns:
            Dict with PR number and URL
        """
        if not self.github:
            raise RuntimeError("GitHub client not authenticated")
        
        try:
            repo = self.github.get_repo(repo_full_name)
            pr = repo.create_pull(
                title=title,
                body=body,
                head=head_branch,
                base=base_branch
            )
            
            return {
                "pr_number": pr.number,
                "pr_url": pr.html_url,
                "id": str(pr.id)
            }
        except GithubException as e:
            raise RuntimeError(f"Error creating pull request: {str(e)}")
    
    def publish_pr_with_gh_cli(
        self,
        repo_path: str,
        branch_name: str,
        title: str,
        body: str,
        base_branch: str = "main"
    ) -> Dict:
        """
        Publish PR using GitHub CLI (gh)
        This is used from the sandbox after code generation
        
        Args:
            repo_path: Local path to repository
            branch_name: Branch name
            title: PR title
            body: PR body
            base_branch: Base branch
            
        Returns:
            Dict with PR URL
        """
        try:
            # Ensure we're authenticated with gh CLI
            result = subprocess.run(
                ["gh", "auth", "status"],
                capture_output=True,
                text=True,
                cwd=repo_path
            )
            
            if result.returncode != 0:
                raise RuntimeError("GitHub CLI not authenticated. Run 'gh auth login'")
            
            # Create PR using gh CLI
            result = subprocess.run(
                [
                    "gh", "pr", "create",
                    "--title", title,
                    "--body", body,
                    "--base", base_branch,
                    "--head", branch_name
                ],
                capture_output=True,
                text=True,
                cwd=repo_path
            )
            
            if result.returncode != 0:
                raise RuntimeError(f"Error creating PR: {result.stderr}")
            
            # Parse PR URL from output
            output = result.stdout.strip()
            pr_url = output.split("\n")[-1] if "\n" in output else output
            
            return {
                "pr_url": pr_url,
                "success": True
            }
        
        except Exception as e:
            raise RuntimeError(f"Error publishing PR with gh CLI: {str(e)}")

