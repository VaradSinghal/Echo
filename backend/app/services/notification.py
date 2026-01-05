"""
Community Notification Service
Sends follow-up messages to users when their feedback is implemented
"""
import tweepy
from typing import List
from app.core.config import settings
from app.models.social_feedback import SocialFeedback
from app.models.pull_request import PullRequest


class NotificationService:
    def __init__(self):
        self.twitter_client = None
        self._init_twitter_client()
    
    def _init_twitter_client(self):
        """Initialize Twitter/X API client for DMs"""
        if all([
            settings.TWITTER_API_KEY,
            settings.TWITTER_API_SECRET,
            settings.TWITTER_ACCESS_TOKEN,
            settings.TWITTER_ACCESS_TOKEN_SECRET
        ]):
            auth = tweepy.OAuthHandler(
                settings.TWITTER_API_KEY,
                settings.TWITTER_API_SECRET
            )
            auth.set_access_token(
                settings.TWITTER_ACCESS_TOKEN,
                settings.TWITTER_ACCESS_TOKEN_SECRET
            )
            self.twitter_client = tweepy.API(auth, wait_on_rate_limit=True)
    
    async def notify_feedback_implemented(
        self,
        feedback_list: List[SocialFeedback],
        pr: PullRequest
    ) -> Dict:
        """
        Notify users that their feedback resulted in a PR
        
        Args:
            feedback_list: List of SocialFeedback objects
            pr: PullRequest that was created
            
        Returns:
            Dict with notification results
        """
        results = {
            "notified": [],
            "failed": []
        }
        
        for feedback in feedback_list:
            if feedback.platform == "twitter":
                try:
                    await self._send_twitter_dm(feedback, pr)
                    results["notified"].append(feedback.id)
                except Exception as e:
                    results["failed"].append({
                        "feedback_id": feedback.id,
                        "error": str(e)
                    })
            elif feedback.platform == "linkedin":
                # TODO: Implement LinkedIn notification
                pass
        
        return results
    
    async def _send_twitter_dm(
        self,
        feedback: SocialFeedback,
        pr: PullRequest
    ):
        """Send Twitter DM to user"""
        if not self.twitter_client:
            raise RuntimeError("Twitter client not initialized")
        
        message = f"""
Hi {feedback.author_username}! 👋

Your feedback has been implemented! We've created a pull request based on your suggestion.

PR: {pr.pr_url}

Thank you for helping improve the project! 🙏
        """.strip()
        
        try:
            # Send DM using Twitter API
            # Note: Twitter API v2 has different DM endpoints
            self.twitter_client.send_direct_message(
                recipient_id=feedback.author_id,
                text=message
            )
        except Exception as e:
            raise RuntimeError(f"Error sending Twitter DM: {str(e)}")
    
    async def reply_to_thread(
        self,
        feedback: SocialFeedback,
        pr: PullRequest
    ):
        """Reply to original social media thread"""
        if feedback.platform == "twitter" and self.twitter_client:
            message = f"Thanks for the feedback! We've implemented it: {pr.pr_url}"
            
            try:
                self.twitter_client.update_status(
                    status=message,
                    in_reply_to_status_id=feedback.reply_id
                )
            except Exception as e:
                print(f"Error replying to thread: {str(e)}")

