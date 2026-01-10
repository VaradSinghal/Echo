"""
Simplified Orchestration Service
Core pipeline: Twitter → Prioritize by likes → Create PR → Close Issue → DM users
"""
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from app.models.social_feedback import SocialFeedback
from app.models.github_issue import GitHubIssue
from app.models.pull_request import PullRequest
from app.models.enums import FeedbackStatus, IssueStatus, PRStatus
from app.services.social_ingestion import SocialIngestionService
from app.services.prioritization import PrioritizationService
from app.services.embedding import EmbeddingService
from app.services.issue_synthesis import IssueSynthesisService
from app.services.github_integration import GitHubIntegrationService
from app.services.community_notification import CommunityNotificationService
from app.core.config import settings
from datetime import datetime


class OrchestrationService:
    def __init__(self):
        self.social_ingestion = SocialIngestionService()
        self.prioritization = PrioritizationService()
        self.embedding = EmbeddingService()
        self.issue_synthesis = IssueSynthesisService()
        self.github = GitHubIntegrationService()
        self.notification = CommunityNotificationService()

    async def process_twitter_post(
        self,
        post_id: str,
        repo_full_name: str,
        github_token: str,
        db: Session
    ) -> Dict:
        """
        Main pipeline: Process Twitter post from ingestion to PR creation
        
        Args:
            post_id: Twitter post ID
            repo_full_name: Repository to create issues/PRs in
            github_token: GitHub access token
            db: Database session
        
        Returns:
            Dictionary with processing results
        """
        # Step 1: Ingest Twitter comments/replies
        feedback_list = await self.social_ingestion.ingest_post_replies(
            post_id, "twitter", db
        )
        
        if not feedback_list:
            return {"status": "no_feedback", "message": "No replies found"}
        
        # Step 2: Generate embeddings and store vectors for all feedback
        for feedback in feedback_list:
            if feedback.text:
                try:
                    embedding = await self.embedding.generate_text_embedding(feedback.text)
                    feedback.embedding = embedding
                    db.commit()
                except Exception as e:
                    print(f"Warning: Failed to generate embedding for feedback {feedback.id}: {e}")
        
        # Step 3: Prioritize feedback by likes (most liked first)
        high_priority_feedback = await self.prioritization.prioritize_feedback(
            feedback_list, db
        )
        
        # Sort by likes (descending)
        high_priority_feedback.sort(key=lambda x: x.likes, reverse=True)
        
        if not high_priority_feedback:
            return {"status": "no_high_priority", "message": "No high-priority feedback found"}
        
        # Step 4: Create GitHub issue from top feedback
        top_feedback = high_priority_feedback[0]  # Most liked
        
        # Synthesize issue from feedback
        issue_title, issue_body = await self.issue_synthesis.synthesize_issue_from_feedback(
            top_feedback, high_priority_feedback[:5]  # Use top 5 for context
        )
        
        # Create GitHub issue
        issue_data = await self.github.create_issue(
            repo_full_name=repo_full_name,
            title=issue_title,
            body=issue_body,
            github_token=github_token
        )
        
        # Save issue to database
        issue = GitHubIssue(
            repo_full_name=repo_full_name,
            issue_number=issue_data["number"],
            issue_url=issue_data["url"],
            title=issue_title,
            body=issue_body,
            social_feedback_ids=[f.id for f in high_priority_feedback[:5]],
            status=IssueStatus.CREATED
        )
        db.add(issue)
        db.commit()
        db.refresh(issue)
        
        return {
            "status": "issue_created",
            "issue_number": issue.issue_number,
            "issue_url": issue.issue_url,
            "feedback_count": len(high_priority_feedback)
        }

    async def create_pr_and_close_issue(
        self,
        issue: GitHubIssue,
        repo_full_name: str,
        github_token: str,
        pr_title: str,
        pr_body: str,
        branch_name: str,
        db: Session
    ) -> Dict:
        """
        Create PR and close the associated issue
        
        Args:
            issue: GitHubIssue object
            repo_full_name: Repository name
            github_token: GitHub access token
            pr_title: PR title
            pr_body: PR body/description
            branch_name: Branch name for PR
            db: Database session
        
        Returns:
            Dictionary with PR and issue status
        """
        # Create PR using GitHub API
        pr_data = await self.github.create_pull_request(
            repo_full_name=repo_full_name,
            title=pr_title,
            body=pr_body,
            head=branch_name,
            base="main",
            github_token=github_token
        )
        
        # Save PR to database
        pr = PullRequest(
            issue_id=issue.id,
            repo_full_name=repo_full_name,
            title=pr_title,
            description=pr_body,
            pr_number=pr_data["number"],
            pr_url=pr_data["url"],
            branch_name=branch_name,
            status=PRStatus.PR_CREATED
        )
        db.add(pr)
        
        # Close the issue
        await self.github.close_issue(
            repo_full_name=repo_full_name,
            issue_number=issue.issue_number,
            github_token=github_token
        )
        
        issue.status = IssueStatus.CLOSED
        issue.closed_at = datetime.utcnow()
        
        db.commit()
        db.refresh(pr)
        
        # Step 5: DM users that their feedback was implemented
        feedback_list = db.query(SocialFeedback).filter(
            SocialFeedback.id.in_(issue.social_feedback_ids)
        ).all()
        
        notification_result = await self.notification.notify_feedback_implemented(
            pr=pr,
            issue=issue,
            feedback_list=feedback_list
        )
        
        return {
            "status": "success",
            "pr_number": pr.pr_number,
            "pr_url": pr.pr_url,
            "issue_closed": True,
            "notifications_sent": notification_result["notifications_sent"]
        }

    def _build_issue_body(self, feedback: SocialFeedback, related_feedback: List[SocialFeedback]) -> str:
        """Build GitHub issue body from feedback"""
        body = f"## Feedback\n\n{feedback.text}\n\n"
        body += f"**Author:** @{feedback.author_username}\n"
        body += f"**Likes:** {feedback.likes} | **Replies:** {feedback.replies} | **Reposts:** {feedback.reposts}\n\n"
        
        if related_feedback:
            body += "## Related Feedback\n\n"
            for related in related_feedback[:3]:
                body += f"- {related.text[:200]}... (by @{related.author_username}, {related.likes} likes)\n\n"
        
        body += f"\n---\n*Generated by Echo from Twitter feedback*"
        return body
