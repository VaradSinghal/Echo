"""
Social Signal Ingestion Service
Monitors X/Twitter and LinkedIn for replies to developer posts
"""
import tweepy
from typing import List, Dict, Optional
from datetime import datetime
from app.core.config import settings
from app.models.enums import FeedbackStatus
from app.db.repositories import social_feedback_repo


class SocialIngestionService:
    def __init__(self):
        self.twitter_client = None
        self._init_twitter_client()

    def _init_twitter_client(self):
        """Initialize Twitter/X API client"""
        if not all([
            settings.TWITTER_API_KEY,
            settings.TWITTER_API_SECRET,
            settings.TWITTER_BEARER_TOKEN
        ]):
            return

        try:
            # Use Bearer Token for read-only operations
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

    async def fetch_replies_to_post(
        self,
        post_id: str,
        platform: str = "twitter"
    ) -> List[Dict]:
        """
        Fetch all replies to a specific post
        
        Args:
            post_id: The ID of the post to monitor
            platform: "twitter" or "linkedin"
        
        Returns:
            List of reply dictionaries
        """
        if platform == "twitter":
            return await self._fetch_twitter_replies(post_id)
        elif platform == "linkedin":
            return await self._fetch_linkedin_replies(post_id)
        else:
            raise ValueError(f"Unsupported platform: {platform}")

    async def _fetch_twitter_replies(self, tweet_id: str) -> List[Dict]:
        """Fetch Twitter replies using Twitter API v2"""
        if not self.twitter_client:
            print("Twitter client not initialized. Check TWITTER_API_KEY, TWITTER_API_SECRET, and TWITTER_BEARER_TOKEN in .env")
            return []

        try:
            replies = []
            
            # Get conversation ID from the original tweet
            try:
                tweet = self.twitter_client.get_tweet(
                    tweet_id,
                    tweet_fields=["conversation_id", "public_metrics", "created_at"],
                    expansions=["author_id"],
                    user_fields=["username", "name"]
                )
                
                if not tweet.data:
                    print(f"Tweet {tweet_id} not found")
                    return []

                conversation_id = tweet.data.conversation_id
            except Exception as e:
                print(f"Error fetching tweet {tweet_id}: {e}")
                # Try using tweet_id as conversation_id
                conversation_id = tweet_id

            # Search for replies in the conversation
            # Note: Twitter API v2 search_recent_tweets requires Academic Research access for full conversation search
            # For now, we'll use a simpler approach
            try:
                query = f"conversation_id:{conversation_id}"
                
                # Use pagination to get all replies
                paginator = tweepy.Paginator(
                    self.twitter_client.search_recent_tweets,
                    query=query,
                    tweet_fields=["public_metrics", "created_at", "author_id", "attachments", "conversation_id"],
                    expansions=["author_id", "attachments.media_keys"],
                    media_fields=["url", "preview_image_url", "type"],
                    max_results=100
                )

                for page in paginator:
                    if not page.data:
                        continue
                    
                    for tweet in page.data:
                        # Skip the original tweet
                        if str(tweet.id) == str(tweet_id):
                            continue
                        
                        # Get author info
                        author_id = tweet.author_id
                        author = None
                        if page.includes and "users" in page.includes:
                            author = next(
                                (u for u in page.includes["users"] if u.id == author_id),
                                None
                            )
                        
                        # Get media
                        media_urls = []
                        if tweet.attachments and "media_keys" in tweet.attachments:
                            if page.includes and "media" in page.includes:
                                for media_key in tweet.attachments["media_keys"]:
                                    media = next(
                                        (m for m in page.includes["media"] if m.media_key == media_key),
                                        None
                                    )
                                    if media and hasattr(media, "url"):
                                        media_urls.append(media.url)
                        
                        reply_data = {
                            "platform": "twitter",
                            "post_id": str(conversation_id),
                            "reply_id": str(tweet.id),
                            "author_id": str(author_id),
                            "author_username": author.username if author else "unknown",
                            "text": tweet.text,
                            "image_urls": media_urls,
                            "screenshot_urls": [],  # Would need separate processing
                            "likes": tweet.public_metrics.get("like_count", 0) if tweet.public_metrics else 0,
                            "replies": tweet.public_metrics.get("reply_count", 0) if tweet.public_metrics else 0,
                            "reposts": tweet.public_metrics.get("retweet_count", 0) if tweet.public_metrics else 0,
                            "views": tweet.public_metrics.get("impression_count", 0) if tweet.public_metrics else 0,
                            "created_at": tweet.created_at.isoformat() if tweet.created_at else datetime.utcnow().isoformat(),
                            "raw_json": tweet.data if hasattr(tweet, "data") else {}
                        }
                        
                        replies.append(reply_data)
            except Exception as search_error:
                print(f"Error searching for replies: {search_error}")
                print("Note: Twitter API v2 search_recent_tweets may require Academic Research access for full conversation search")
                # Return empty list if search fails
                return []
            
            return replies

        except Exception as e:
            print(f"Error fetching Twitter replies: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def _fetch_linkedin_replies(self, post_id: str) -> List[Dict]:
        """Fetch LinkedIn replies using LinkedInIngestionService"""
        from app.services.linkedin_ingestion import linkedin_service
        # LinkedIn URLs can be complex, so we assume post_id might be a URL or just the ID
        return await linkedin_service.ingest_post_comments(post_id)

    async def save_feedback(
        self,
        feedback_data: Dict
    ) -> Dict:
        """
        Save social feedback to database
        
        Args:
            feedback_data: Dictionary containing feedback data
        
        Returns:
            Saved feedback dictionary with id
        """
        # Check if feedback already exists
        existing = social_feedback_repo.get_by_reply_id(feedback_data["reply_id"])

        if existing:
            # Update existing feedback
            update_data = {}
            for key, value in feedback_data.items():
                if key != "reply_id":  # Don't update the unique identifier
                    update_data[key] = value
            update_data["processed_at"] = datetime.utcnow()
            social_feedback_repo.update(existing["id"], update_data)
            existing.update(update_data)
            return existing

        # Create new feedback
        feedback_dict = {
            "platform": feedback_data["platform"],
            "post_id": feedback_data["post_id"],
            "reply_id": feedback_data["reply_id"],
            "author_id": feedback_data["author_id"],
            "author_username": feedback_data["author_username"],
            "text": feedback_data.get("text"),
            "image_urls": feedback_data.get("image_urls", []),
            "screenshot_urls": feedback_data.get("screenshot_urls", []),
            "likes": feedback_data.get("likes", 0),
            "replies": feedback_data.get("replies", 0),
            "reposts": feedback_data.get("reposts", 0),
            "views": feedback_data.get("views", 0),
            "status": FeedbackStatus.PENDING.value,
            "raw_json": feedback_data.get("raw_json", {}),
        }
        
        # Add repository association if provided
        if "repo_full_name" in feedback_data:
            feedback_dict["repo_full_name"] = feedback_data["repo_full_name"]
        
        if "created_at" in feedback_data:
            if isinstance(feedback_data["created_at"], str):
                feedback_dict["created_at"] = datetime.fromisoformat(feedback_data["created_at"])
            else:
                feedback_dict["created_at"] = feedback_data["created_at"]
        else:
            feedback_dict["created_at"] = datetime.utcnow()

        feedback_id = social_feedback_repo.create_feedback(feedback_dict)
        feedback_dict["id"] = feedback_id
        return feedback_dict

    async def ingest_post_replies(
        self,
        post_id: str,
        platform: str,
        repo_full_name: Optional[str] = None
    ) -> List[Dict]:
        """
        Main ingestion method: fetch and save all replies to a post
        
        Args:
            post_id: The post ID to monitor
            platform: "twitter" or "linkedin"
            repo_full_name: Optional repository to associate feedback with
        
        Returns:
            List of saved feedback dictionaries
        """
        # Fetch replies
        replies = await self.fetch_replies_to_post(post_id, platform)
        
        # If repo_full_name not provided, try to get from mapping
        if not repo_full_name:
            from app.db.repositories import post_repository_mapping_repo
            repo_full_name = post_repository_mapping_repo.get_repo_by_post(post_id, platform)
        
        # Save each reply with repository association
        saved_feedback = []
        for reply_data in replies:
            # Add repository association if available
            if repo_full_name:
                reply_data["repo_full_name"] = repo_full_name
            feedback = await self.save_feedback(reply_data)
            saved_feedback.append(feedback)
        
        return saved_feedback
