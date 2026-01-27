"""
Simplified Orchestration Service
Core pipeline: Twitter → Prioritize by likes → Create PR → Close Issue → DM users
"""
from typing import List, Optional, Dict
from pathlib import Path
from app.models.enums import FeedbackStatus, IssueStatus, PRStatus, ClusterStatus
from app.services.social_ingestion import SocialIngestionService
from app.services.prioritization import PrioritizationService
from app.services.embedding import EmbeddingService
from app.services.issue_synthesis import IssueSynthesisService
from app.services.github_integration import GitHubIntegrationService
from app.services.community_notification import CommunityNotificationService
from app.services.repository_analysis import RepositoryAnalysisService
from app.services.code_generation import CodeGenerationService
from app.services.verification import VerificationService
from app.services.pr_creation import PRCreationService
from app.services.pinecone_service import pinecone_service
from app.services.ai_classifier import ai_classifier
from app.db.repositories import (
    social_feedback_repo, github_issue_repo, pull_request_repo,
    post_repository_mapping_repo, feedback_cluster_repo
)
from app.core.config import settings
from app.models.repository_analysis import RepositoryAnalysis
from app.models.pull_request import PullRequest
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
                            "likes": feedback.get("likes", 1), # Default to 1
                            "repo_full_name": repo_full_name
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

    async def process_top_feedback_to_pr(
        self,
        repo_full_name: str,
        github_token: str,
        min_likes: int = 1,
        max_feedback: int = 1,
        semantic_top_k: int = 25
    ) -> Dict:
        """
        Process top liked feedback into code changes and open a PR.
        """
        # Step 1: Retrieve top liked feedback using Pinecone semantic search
        feedback_list = await self._get_semantic_top_feedback(
            repo_full_name=repo_full_name,
            min_likes=min_likes,
            limit=max_feedback,
            top_k=semantic_top_k
        )

        if not feedback_list:
            return {
                "status": "no_feedback",
                "message": "No feedback found meeting like threshold",
                "min_likes": min_likes
            }

        # Step 1.5: AI Classification/Filtering (DISABLED by user request)
        # print(f"🤖 Filtering {len(feedback_list)} feedback items with AI...", flush=True)
        # filtered_feedback = await ai_classifier.classify_suggestions(feedback_list)
        
        # if not filtered_feedback:
        #      print("⚠️ AI filtered out all feedback as non-actionable.", flush=True)
        #      return {
        #          "status": "filtered_out",
        #          "message": "No actionable feedback found after AI classification"
        #      }
        
        # feedback_list = filtered_feedback
        print(f"✅ Proceeding with {len(feedback_list)} feedback items (AI classification skipped).", flush=True)

        for feedback in feedback_list:
            social_feedback_repo.update(feedback["id"], {
                "status": FeedbackStatus.PROCESSING.value,
                "processed_at": datetime.utcnow()
            })

        # Step 2: Create cluster and synthesize issue
        total_engagement = sum(
            (f.get("likes") or 0) + (f.get("replies") or 0) + (f.get("reposts") or 0)
            for f in feedback_list
        )
        cluster_id = feedback_cluster_repo.create_cluster({
            "github_repo_full_name": repo_full_name,
            "feedback_ids": [f["id"] for f in feedback_list],
            "total_engagement": total_engagement,
            "status": ClusterStatus.PENDING.value
        })
        cluster = feedback_cluster_repo.get_by_id(cluster_id)

        for feedback in feedback_list:
            social_feedback_repo.update(feedback["id"], {"cluster_id": cluster_id})

        issue_data = await self.issue_synthesis.synthesize_issue(cluster, feedback_list)
        cluster = feedback_cluster_repo.get_by_id(cluster_id)

        # Step 3: Analyze repository
        repo_analysis_service = RepositoryAnalysisService()
        repo_url = f"https://github.com/{repo_full_name}.git"
        repo_analysis = await repo_analysis_service.analyze_repository(
            repo_full_name=repo_full_name,
            repo_url=repo_url,
            github_token=github_token
        )
        feedback_cluster_repo.update(cluster_id, {"status": ClusterStatus.REPO_ANALYZED.value})

        # Step 4: Generate code in sandbox
        code_service = CodeGenerationService()
        code_result = await code_service.generate_test_first_implementation(
            cluster=cluster,
            repo_analysis=repo_analysis,
            issue_description=issue_data.get("description", "")
        )
        feedback_cluster_repo.update(cluster_id, {"status": ClusterStatus.CODE_GENERATED.value})

        # Step 5: Create PR record and verify
        pr_id = pull_request_repo.create_pr({
            "cluster_id": cluster_id,
            "repo_full_name": repo_full_name,
            "title": issue_data.get("title") or cluster.get("issue_title", ""),
            "description": issue_data.get("description", ""),
            "implementation_plan": code_result.get("implementation_plan", ""),
            "status": PRStatus.VERIFYING.value
        })
        pr_record = pull_request_repo.get_by_id(pr_id)

        verification_service = VerificationService()
        repo_obj = RepositoryAnalysis(**repo_analysis)
        pr_obj = PullRequest(**pr_record)
        verification_result = await verification_service.verify_implementation(
            repo_path=Path(settings.SANDBOX_BASE_PATH) / repo_full_name.replace("/", "_"),
            repo_analysis=repo_obj,
            pr=pr_obj
        )

        pull_request_repo.update(pr_id, {
            "verification_result": verification_result,
            "tests_passing": verification_result.get("tests_passed", False),
            "build_passing": verification_result.get("build_passed", False),
            "lint_passing": verification_result.get("lint_passed", False),
            "retry_count": pr_record.get("retry_count", 0) + 1
        })
        pr_record = pull_request_repo.get_by_id(pr_id)

        # Step 6: Create PR on GitHub
        pr_creation_service = PRCreationService()
        pr_data = await pr_creation_service.create_pull_request(
            pr=pr_record,
            cluster=cluster,
            repo_analysis=repo_analysis,
            github_token=github_token
        )
        feedback_cluster_repo.update(cluster_id, {"status": ClusterStatus.PR_CREATED.value})

        for feedback in feedback_list:
            social_feedback_repo.update(feedback["id"], {
                "status": FeedbackStatus.PROCESSED.value,
                "processed_at": datetime.utcnow()
            })

        return {
            "status": "pr_created",
            "cluster_id": cluster_id,
            "pr_number": pr_data.get("number"),
            "pr_url": pr_data.get("url"),
            "verification": {
                "tests_passed": verification_result.get("tests_passed", False),
                "build_passed": verification_result.get("build_passed", False),
                "lint_passed": verification_result.get("lint_passed", False)
            }
        }

    async def _get_semantic_top_feedback(
        self,
        repo_full_name: str,
        min_likes: int = 1,
        limit: int = 1,
        top_k: int = 25
    ) -> List[Dict]:
        """
        Use Pinecone similarity search to find candidates, then pick top liked.
        """
        feedback_pool = social_feedback_repo.get_by_repo(repo_full_name)
        feedback_pool = [f for f in feedback_pool if f.get("text")]

        if not feedback_pool:
            return []

        # Choose a seed comment to anchor semantic search (most recent)
        def _created_at_value(item: Dict) -> datetime:
            return item.get("created_at") or datetime.min

        feedback_pool.sort(key=_created_at_value, reverse=True)
        seed_feedback = feedback_pool[0]

        query_vector = await self.embedding.generate_text_embedding(
            seed_feedback.get("text", "")
        )
        if not query_vector:
            # Fallback to top liked from Firebase if embedding fails
            return [
                f for f in social_feedback_repo.get_top_liked(
                    repo_full_name=repo_full_name,
                    min_likes=min_likes,
                    limit=limit
                )
                if f.get("text")
            ]

        try:
            matches = pinecone_service.query_vectors(
                query_vector=query_vector,
                top_k=top_k,
                include_metadata=True
            )
        except Exception as e:
            print(f"Warning: Pinecone query failed, falling back to Firestore: {e}")
            return [
                f for f in social_feedback_repo.get_top_liked(
                    repo_full_name=repo_full_name,
                    min_likes=min_likes,
                    limit=limit
                )
                if f.get("text")
            ]

        # Load matched feedback from Firestore and filter
        matched_feedback = []
        for match in matches:
            feedback = social_feedback_repo.get_by_id(match.get("id"))
            if not feedback:
                continue
            if feedback.get("repo_full_name") != repo_full_name:
                continue
            if not feedback.get("text"):
                continue
            if (feedback.get("likes") or 0) < min_likes:
                continue
            matched_feedback.append(feedback)

        if not matched_feedback:
            return []

        matched_feedback.sort(key=lambda x: x.get("likes", 0), reverse=True)
        if limit:
            return matched_feedback[:limit]
        return matched_feedback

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
