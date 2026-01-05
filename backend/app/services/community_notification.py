"""
Community Notification Service
Notifies users when their feedback results in a PR
"""
import tweepy
from typing import List, Dict
from app.core.config import settings
from app.models.social_feedback import SocialFeedback
from app.models.pull_request import PullRequest
from app.models.feedback_cluster import FeedbackCluster


class CommunityNotificationService:
    def __init__(self):
        self.twitter_client = None
        self._init_twitter_client()

    def _init_twitter_client(self):
        """Initialize Twitter/X API client for DMs"""
        if not all([
            settings.TWITTER_API_KEY,
            settings.TWITTER_API_SECRET,
            settings.TWITTER_ACCESS_TOKEN,
            settings.TWITTER_ACCESS_TOKEN_SECRET
        ]):
            return

        try:
            self.twitter_client = tweepy.Client(
                bearer_token=settings.TWITTER_BEARER_TOKEN,
                consumer_key=settings.TWITTER_API_KEY,
                consumer_secret=settings.TWITTER_API_SECRET,
                access_token=settings.TWITTER_ACCESS_TOKEN,
                access_token_secret=settings.TWITTER_ACCESS_TOKEN_SECRET,
                wait_on_rate_limit=True
            )
        except Exception as e:
            print(f"Failed to initialize Twitter client: {e}")

    async def notify_feedback_implemented(
        self,
        pr: PullRequest,
        cluster: FeedbackCluster,
        feedback_list: List[SocialFeedback]
    ) -> Dict:
        """
        Notify users that their feedback has been implemented
        
        Args:
            pr: PullRequest object
            cluster: FeedbackCluster object
            feedback_list: List of SocialFeedback objects
        
        Returns:
            Dictionary with notification results
        """
        notifications_sent = 0
        errors = []
        
        for feedback in feedback_list:
            if feedback.platform == "twitter":
                try:
                    await self._send_twitter_dm(
                        user_id=feedback.author_id,
                        username=feedback.author_username,
                        pr_url=pr.pr_url,
                        issue_title=cluster.issue_title
                    )
                    notifications_sent += 1
                except Exception as e:
                    errors.append(f"Failed to notify {feedback.author_username}: {str(e)}")
            # TODO: Add LinkedIn notification
        
        return {
            "notifications_sent": notifications_sent,
            "errors": errors
        }

    async def _send_twitter_dm(
        self,
        user_id: str,
        username: str,
        pr_url: str,
        issue_title: str
    ):
        """Send Twitter DM to user"""
        if not self.twitter_client:
            raise Exception("Twitter client not initialized")
        
        message = f"""Hi @{username}! 👋

Your feedback has been implemented! We've created a pull request based on your suggestion:

"{issue_title}"

View the PR: {pr_url}

Thanks for helping improve the project! 🙏"""
        
        # Note: Twitter API v2 DM requires special permissions
        # This is a placeholder - actual implementation depends on API access
        try:
            # Use Twitter API to send DM
            # self.twitter_client.create_direct_message(...)
            print(f"Would send DM to {username}: {message}")
        except Exception as e:
            raise Exception(f"Failed to send DM: {str(e)}")

