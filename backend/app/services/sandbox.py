"""
Sandbox Service
Manages isolated execution environments for code testing
"""
from typing import Optional
import os
import shutil
import tempfile
from git import Repo
from app.core.config import settings


class SandboxService:
    def __init__(self):
        self.base_path = settings.SANDBOX_BASE_PATH
        os.makedirs(self.base_path, exist_ok=True)
    
    def create_sandbox(
        self,
        repo_url: str,
        branch: Optional[str] = None
    ) -> str:
        """
        Clone repository into isolated sandbox
        
        Args:
            repo_url: Repository URL
            branch: Optional branch to checkout
            
        Returns:
            Path to sandbox directory
        """
        # Create unique sandbox directory
        sandbox_id = os.urandom(8).hex()
        sandbox_path = os.path.join(self.base_path, sandbox_id)
        
        try:
            # Clone repository
            repo = Repo.clone_from(repo_url, sandbox_path)
            
            # Checkout branch if specified
            if branch:
                repo.git.checkout(branch)
            
            return sandbox_path
        
        except Exception as e:
            # Cleanup on error
            if os.path.exists(sandbox_path):
                shutil.rmtree(sandbox_path)
            raise RuntimeError(f"Error creating sandbox: {str(e)}")
    
    def cleanup_sandbox(self, sandbox_path: str):
        """Remove sandbox directory"""
        if os.path.exists(sandbox_path):
            shutil.rmtree(sandbox_path)
    
    def create_branch(
        self,
        sandbox_path: str,
        branch_name: str,
        base_branch: str = "main"
    ) -> bool:
        """
        Create a new branch in sandbox
        
        Args:
            sandbox_path: Path to sandbox
            branch_name: Name of new branch
            base_branch: Base branch to branch from
            
        Returns:
            True if successful
        """
        try:
            repo = Repo(sandbox_path)
            
            # Checkout base branch
            repo.git.checkout(base_branch)
            repo.git.pull()
            
            # Create and checkout new branch
            repo.git.checkout("-b", branch_name)
            
            return True
        
        except Exception as e:
            raise RuntimeError(f"Error creating branch: {str(e)}")
    
    def commit_changes(
        self,
        sandbox_path: str,
        message: str,
        author_name: str = "Echo Bot",
        author_email: str = "echo@echo.dev"
    ) -> bool:
        """
        Commit changes in sandbox
        
        Args:
            sandbox_path: Path to sandbox
            message: Commit message
            author_name: Author name
            author_email: Author email
            
        Returns:
            True if successful
        """
        try:
            repo = Repo(sandbox_path)
            
            # Add all changes
            repo.git.add(A=True)
            
            # Commit
            repo.index.commit(
                message,
                author=f"{author_name} <{author_email}>"
            )
            
            return True
        
        except Exception as e:
            raise RuntimeError(f"Error committing changes: {str(e)}")

