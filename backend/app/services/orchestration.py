"""
Simplified Orchestration Service
Core pipeline: Twitter → Prioritize by likes → Create PR → Close Issue → DM users
"""
from typing import List, Optional, Dict
from app.models.enums import FeedbackStatus, IssueStatus, PRStatus
from app.services.social_ingestion import SocialIngestionService
from app.services.prioritization import PrioritizationService
from app.services.embedding import EmbeddingService
from app.services.issue_synthesis import IssueSynthesisService
from app.services.github_integration import GitHubIntegrationService
from app.services.community_notification import CommunityNotificationService
from app.services.pinecone_service import pinecone_service
from app.services.ai_classifier import ai_classifier
from app.db.repositories import (
    social_feedback_repo, github_issue_repo, pull_request_repo,
    post_repository_mapping_repo
)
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

    async def process_social_post(
        self,
        post_id: str,
        platform: str,
        repo_full_name: str,
        github_token: str
    ) -> Dict:
        """
        Main pipeline: Process social post from ingestion to PR creation
        
        Args:
            post_id: Post ID or URL
            platform: "twitter", "linkedin", or "reddit"
            repo_full_name: Repository to create issues/PRs in
            github_token: GitHub access token
        
        Returns:
            Dictionary with processing results
        """
        # Normalize post_id (especially for LinkedIn URLs)
        clean_post_id = post_id
        if platform == "linkedin":
            from app.services.linkedin_ingestion import linkedin_service
            clean_post_id = linkedin_service.extract_post_id(post_id) or post_id

        # Step 0: Create post-to-repository mapping
        post_repository_mapping_repo.create_mapping(
            post_id=clean_post_id,
            platform=platform,
            repo_full_name=repo_full_name
        )
        
        # Step 1: Ingest comments/replies with repository association
        feedback_list = await self.social_ingestion.ingest_post_replies(
            post_id, platform, repo_full_name=repo_full_name
        )
        
        if not feedback_list:
            return {"status": "no_feedback", "message": "No replies found"}
        
        # Step 2: Generate embeddings and store vectors for all feedback
        for feedback in feedback_list:
            if feedback.get("text"):
                try:
                    embedding = await self.embedding.generate_text_embedding(feedback["text"])
                    # Store embedding in Pinecone
                    pinecone_service.upsert_vector(
                        vector_id=feedback["id"],
                        vector=embedding,
                        metadata={
                            "feedback_id": feedback["id"],
                            "text": feedback["text"][:500],  # Truncate for metadata
                            "platform": feedback.get("platform", platform),
                            "likes": feedback.get("likes", 1) # Default to 1
                        }
                    )
                    # Update feedback to mark embedding as stored
                    social_feedback_repo.update_embedding(feedback["id"], embedding)
                except Exception as e:
                    print(f"Warning: Failed to generate embedding for feedback {feedback['id']}: {e}")
        
        # Step 3: Prioritize feedback by likes (most liked first)
        high_priority_feedback = await self.prioritization.prioritize_feedback(
            feedback_list
        )
        
        # Sort by likes (descending)
        high_priority_feedback.sort(key=lambda x: x.get("likes", 0), reverse=True)
        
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
        issue_dict = {
            "repo_full_name": repo_full_name,
            "issue_number": issue_data["number"],
            "issue_url": issue_data["url"],
            "title": issue_title,
            "body": issue_body,
            "social_feedback_ids": [f["id"] for f in high_priority_feedback[:5]],
            "status": IssueStatus.CREATED.value
        }
        issue_id = github_issue_repo.create_issue(issue_dict)
        issue_dict["id"] = issue_id
        
        return {
            "status": "issue_created",
            "issue_number": issue_dict["issue_number"],
            "issue_url": issue_dict["issue_url"],
            "feedback_count": len(high_priority_feedback)
        }

    async def create_pr_and_close_issue(
        self,
        issue: Dict,
        repo_full_name: str,
        github_token: str,
        pr_title: str,
        pr_body: str,
        branch_name: str
    ) -> Dict:
        """
        Create PR and close the associated issue
        
        Args:
            issue: GitHub issue dictionary
            repo_full_name: Repository name
            github_token: GitHub access token
            pr_title: PR title
            pr_body: PR body/description
            branch_name: Branch name for PR
        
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
        pr_dict = {
            "issue_id": issue["id"],
            "repo_full_name": repo_full_name,
            "title": pr_title,
            "description": pr_body,
            "pr_number": pr_data["number"],
            "pr_url": pr_data["url"],
            "branch_name": branch_name,
            "status": PRStatus.PR_CREATED.value
        }
        pr_id = pull_request_repo.create_pr(pr_dict)
        pr_dict["id"] = pr_id
        
        # Close the issue
        await self.github.close_issue(
            repo_full_name=repo_full_name,
            issue_number=issue["issue_number"],
            github_token=github_token
        )
        
        github_issue_repo.update(issue["id"], {
            "status": IssueStatus.CLOSED.value,
            "closed_at": datetime.utcnow()
        })
        
        # Step 5: DM users that their feedback was implemented
        feedback_ids = issue.get("social_feedback_ids", [])
        feedback_list = []
        for feedback_id in feedback_ids:
            feedback = social_feedback_repo.get_by_id(feedback_id)
            if feedback:
                feedback_list.append(feedback)
        
        notification_result = await self.notification.notify_feedback_implemented(
            pr=pr_dict,
            issue=issue,
            feedback_list=feedback_list
        )
        
        return {
            "status": "success",
            "pr_number": pr_dict["pr_number"],
            "pr_url": pr_dict["pr_url"],
            "issue_closed": True,
            "notifications_sent": notification_result["notifications_sent"]
        }

    def _build_issue_body(self, feedback: Dict, related_feedback: List[Dict]) -> str:
        """Build GitHub issue body from feedback"""
        body = f"## Feedback\n\n{feedback.get('text', '')}\n\n"
        body += f"**Author:** @{feedback.get('author_username', 'unknown')}\n"
        body += f"**Likes:** {feedback.get('likes', 0)} | **Replies:** {feedback.get('replies', 0)} | **Reposts:** {feedback.get('reposts', 0)}\n\n"
        
        if related_feedback:
            body += "## Related Feedback\n\n"
            for related in related_feedback[:3]:
                body += f"- {related.get('text', '')[:200]}... (by @{related.get('author_username', 'unknown')}, {related.get('likes', 0)} likes)\n\n"
        
        body += f"\n---\n*Generated by Echo from Twitter feedback*"
        return body
