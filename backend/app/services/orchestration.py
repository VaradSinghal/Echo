"""
Orchestration Service
Coordinates the entire pipeline from social feedback to PR creation
"""
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from app.models.social_feedback import SocialFeedback
from app.models.feedback_cluster import FeedbackCluster
from app.models.github_issue import GitHubIssue
from app.models.pull_request import PullRequest
from app.models.repository_analysis import RepositoryAnalysis
from app.models.enums import FeedbackStatus, ClusterStatus, IssueStatus, PRStatus
from app.services.social_ingestion import SocialIngestionService
from app.services.prioritization import PrioritizationService
from app.services.clustering import ClusteringService
from app.services.issue_synthesis import IssueSynthesisService
from app.services.repository_analysis import RepositoryAnalysisService
from app.services.code_generation import CodeGenerationService
from app.services.verification import VerificationService
from app.services.pr_creation import PRCreationService
from app.services.github_integration import GitHubIntegrationService
from app.core.config import settings
from pathlib import Path
from datetime import datetime


class OrchestrationService:
    def __init__(self):
        self.social_ingestion = SocialIngestionService()
        self.prioritization = PrioritizationService()
        self.clustering = ClusteringService()
        self.issue_synthesis = IssueSynthesisService()
        self.repo_analysis = RepositoryAnalysisService()
        self.code_generation = CodeGenerationService()
        self.verification = VerificationService()
        self.pr_creation = PRCreationService()
        self.github = GitHubIntegrationService()

    async def process_social_post(
        self,
        post_id: str,
        platform: str,
        repo_full_name: str,
        github_token: str,
        db: Session
    ) -> List[FeedbackCluster]:
        """
        Main pipeline: Process social post from ingestion to issue synthesis
        
        Args:
            post_id: Social media post ID
            platform: "twitter" or "linkedin"
            repo_full_name: Repository to create issues in
            github_token: GitHub access token
            db: Database session
        
        Returns:
            List of created FeedbackCluster objects
        """
        # Step 1: Ingest social feedback
        feedback_list = await self.social_ingestion.ingest_post_replies(
            post_id, platform, db
        )
        
        if not feedback_list:
            return []
        
        # Step 2: Prioritize feedback
        high_priority_feedback = await self.prioritization.prioritize_feedback(
            feedback_list, db
        )
        
        if not high_priority_feedback:
            return []
        
        # Step 3: Cluster similar feedback
        clusters = await self.clustering.create_clusters(high_priority_feedback, db)
        
        if not clusters:
            return []
        
        # Step 4: Synthesize issues
        await self.issue_synthesis.batch_synthesize_issues(clusters, db)
        
        return clusters

    async def create_github_issue(
        self,
        cluster: FeedbackCluster,
        repo_full_name: str,
        github_token: str,
        db: Session
    ) -> GitHubIssue:
        """
        Create GitHub issue from cluster (requires developer approval)
        
        Args:
            cluster: FeedbackCluster object
            repo_full_name: Repository to create issue in
            github_token: GitHub access token
            db: Database session
        
        Returns:
            Created GitHubIssue object
        """
        # Check if already created
        if cluster.github_issue_number:
            return db.query(GitHubIssue).filter(
                GitHubIssue.cluster_id == cluster.id
            ).first()
        
        # Create issue via GitHub API
        issue_data = await self.github.create_issue(
            repo_full_name=repo_full_name,
            title=cluster.issue_title,
            body=self._build_issue_body(cluster),
            github_token=github_token
        )
        
        # Save issue
        issue = GitHubIssue(
            cluster_id=cluster.id,
            repo_full_name=repo_full_name,
            issue_number=issue_data["number"],
            issue_url=issue_data["url"],
            title=cluster.issue_title,
            body=cluster.issue_description,
            social_feedback_ids=cluster.feedback_ids,
            status=IssueStatus.CREATED
        )
        
        db.add(issue)
        
        # Update cluster
        cluster.github_issue_number = issue_data["number"]
        cluster.github_issue_url = issue_data["url"]
        cluster.status = ClusterStatus.ISSUE_CREATED
        
        db.commit()
        db.refresh(issue)
        
        return issue

    async def generate_and_create_pr(
        self,
        cluster: FeedbackCluster,
        issue: GitHubIssue,
        repo_full_name: str,
        github_token: str,
        db: Session
    ) -> PullRequest:
        """
        Generate code and create PR (requires developer approval)
        
        Args:
            cluster: FeedbackCluster object
            issue: GitHubIssue object
            repo_full_name: Repository name
            github_token: GitHub access token
            db: Database session
        
        Returns:
            Created PullRequest object
        """
        # Step 1: Analyze repository (if not already done)
        repo_analysis = await self.repo_analysis.analyze_repository(
            repo_full_name=repo_full_name,
            repo_url=f"https://github.com/{repo_full_name}",
            github_token=github_token,
            db=db
        )
        
        # Step 2: Generate test-first code
        code_result = await self.code_generation.generate_test_first_implementation(
            cluster=cluster,
            repo_analysis=repo_analysis,
            issue_description=issue.body,
            db=db
        )
        
        # Step 3: Verify implementation
        verification_result = await self.verification.verify_implementation(
            repo_path=Path(settings.SANDBOX_BASE_PATH) / repo_full_name.replace("/", "_"),
            repo_analysis=repo_analysis,
            pr=None  # Will create PR object
        )
        
        # Step 4: Create PR object
        pr = PullRequest(
            cluster_id=cluster.id,
            issue_id=issue.id,
            repo_full_name=repo_full_name,
            title=f"Fix: {cluster.issue_title}",
            description=code_result["implementation_plan"],
            implementation_plan=code_result["implementation_plan"],
            modified_files=code_result["implementation_files"],
            test_files=code_result["test_files"],
            verification_result=verification_result,
            tests_passing=verification_result["tests_passed"],
            build_passing=verification_result["build_passed"],
            lint_passing=verification_result["lint_passed"],
            confidence_score=self._calculate_confidence(verification_result),
            status=PRStatus.CODE_GENERATING
        )
        
        db.add(pr)
        db.commit()
        db.refresh(pr)
        
        # Step 5: Create PR on GitHub
        pr_data = await self.pr_creation.create_pull_request(
            pr=pr,
            cluster=cluster,
            repo_analysis=repo_analysis,
            github_token=github_token,
            db=db
        )
        
        return pr

    def _build_issue_body(self, cluster: FeedbackCluster) -> str:
        """Build GitHub issue body from cluster"""
        body = f"{cluster.issue_description}\n\n"
        body += f"## Expected Behavior\n\n{cluster.expected_behavior}\n\n"
        body += f"## Actual Behavior\n\n{cluster.actual_behavior}\n\n"
        
        if cluster.representative_quotes:
            body += "## User Feedback\n\n"
            for quote in cluster.representative_quotes:
                body += f"> {quote}\n\n"
        
        body += f"\n---\n*Generated by Echo from {len(cluster.feedback_ids)} user feedback items*"
        return body

    def _calculate_confidence(self, verification_result: Dict) -> float:
        """Calculate confidence score based on verification results"""
        score = 0.0
        
        if verification_result.get("tests_passed"):
            score += 40.0
        if verification_result.get("build_passed"):
            score += 30.0
        if verification_result.get("lint_passed"):
            score += 20.0
        if verification_result.get("type_check_passed"):
            score += 10.0
        
        return score
