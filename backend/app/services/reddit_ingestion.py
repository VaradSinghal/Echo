"""
Reddit Ingestion Service
Fetches comments and posts from Reddit using PRAW
"""
import praw
from typing import List, Dict, Optional
from datetime import datetime
import re
from app.core.config import settings
from app.models.enums import FeedbackStatus, Platform
from app.db.repositories import social_feedback_repo


class RedditIngestionService:
    def __init__(self):
        self.reddit = None
        self._init_reddit_client()
    
    def _init_reddit_client(self):
        """Initialize Reddit API client using PRAW"""
        if not settings.REDDIT_CLIENT_ID or not settings.REDDIT_CLIENT_SECRET:
            print("⚠ Reddit API credentials not configured")
            return
        
        try:
            self.reddit = praw.Reddit(
                client_id=settings.REDDIT_CLIENT_ID,
                client_secret=settings.REDDIT_CLIENT_SECRET,
                user_agent=settings.REDDIT_USER_AGENT,
                username=settings.REDDIT_USERNAME or None,
                password=settings.REDDIT_PASSWORD or None,
            )
            # Test the connection
            self.reddit.user.me()
            print("✓ Reddit API client initialized")
        except Exception as e:
            print(f"⚠ Reddit API initialization failed: {e}")
            # Create read-only client
            try:
                self.reddit = praw.Reddit(
                    client_id=settings.REDDIT_CLIENT_ID,
                    client_secret=settings.REDDIT_CLIENT_SECRET,
                    user_agent=settings.REDDIT_USER_AGENT,
                )
                print("✓ Reddit API client initialized (read-only mode)")
            except Exception as e2:
                print(f"✗ Reddit API completely failed: {e2}")
                self.reddit = None
    
    def extract_post_id(self, url_or_id: str) -> Optional[str]:
        """
        Extract Reddit post ID from URL or return ID if already an ID
        
        Supports formats:
        - https://www.reddit.com/r/subreddit/comments/abc123/title/
        - https://reddit.com/r/subreddit/comments/abc123/
        - reddit.com/comments/abc123
        - abc123 (direct ID)
        """
        # If it's already a short ID (6-7 alphanumeric chars)
        if re.match(r'^[a-z0-9]{5,8}$', url_or_id, re.IGNORECASE):
            return url_or_id
        
        # Extract from URL
        patterns = [
            r'reddit\.com/r/\w+/comments/([a-z0-9]+)',
            r'reddit\.com/comments/([a-z0-9]+)',
            r'redd\.it/([a-z0-9]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url_or_id, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
    
    def fetch_post_comments(
        self,
        post_url_or_id: str,
        limit: int = 100,
        sort: str = "top"
    ) -> List[Dict]:
        """
        Fetch all comments from a Reddit post
        
        Args:
            post_url_or_id: Reddit post URL or ID
            limit: Maximum number of comments to fetch
            sort: Sort order ('top', 'best', 'new', 'controversial')
        
        Returns:
            List of comment dictionaries
        """
        if not self.reddit:
            print("⚠ Reddit client not initialized")
            return []
        
        post_id = self.extract_post_id(post_url_or_id)
        if not post_id:
            print(f"✗ Could not extract post ID from: {post_url_or_id}")
            return []
        
        try:
            submission = self.reddit.submission(id=post_id)
            submission.comment_sort = sort
            submission.comments.replace_more(limit=0)  # Don't expand "load more" threads
            
            comments = []
            for comment in submission.comments.list()[:limit]:
                if hasattr(comment, 'body') and comment.body and comment.body != '[deleted]':
                    comments.append({
                        "id": comment.id,
                        "author": str(comment.author) if comment.author else "[deleted]",
                        "text": comment.body,
                        "score": comment.score,
                        "created_utc": datetime.utcfromtimestamp(comment.created_utc),
                        "permalink": f"https://reddit.com{comment.permalink}",
                        "parent_id": comment.parent_id,
                        "is_submitter": comment.is_submitter,
                        "awards": len(comment.all_awardings) if hasattr(comment, 'all_awardings') else 0,
                        "replies_count": len(comment.replies) if hasattr(comment, 'replies') else 0,
                    })
            
            print(f"✓ Fetched {len(comments)} comments from Reddit post {post_id}")
            return comments
            
        except Exception as e:
            print(f"✗ Failed to fetch Reddit comments: {e}")
            return []
    
    def search_subreddit(
        self,
        subreddit_name: str,
        query: str,
        limit: int = 25,
        time_filter: str = "week"
    ) -> List[Dict]:
        """
        Search a subreddit for posts matching a query
        
        Args:
            subreddit_name: Name of the subreddit (without r/)
            query: Search query
            limit: Maximum number of posts to return
            time_filter: Time filter ('hour', 'day', 'week', 'month', 'year', 'all')
        
        Returns:
            List of post dictionaries
        """
        if not self.reddit:
            return []
        
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            posts = []
            
            for submission in subreddit.search(query, limit=limit, time_filter=time_filter):
                posts.append({
                    "id": submission.id,
                    "title": submission.title,
                    "text": submission.selftext,
                    "author": str(submission.author) if submission.author else "[deleted]",
                    "score": submission.score,
                    "upvote_ratio": submission.upvote_ratio,
                    "num_comments": submission.num_comments,
                    "created_utc": datetime.utcfromtimestamp(submission.created_utc),
                    "url": submission.url,
                    "permalink": f"https://reddit.com{submission.permalink}",
                })
            
            return posts
            
        except Exception as e:
            print(f"✗ Failed to search subreddit: {e}")
            return []
    
    def calculate_priority_score(self, comment: Dict) -> float:
        """
        Calculate priority score for a Reddit comment
        
        Formula: score × 2 + awards × 10 + replies × 3
        """
        score = comment.get("score", 0)
        awards = comment.get("awards", 0)
        replies = comment.get("replies_count", 0)
        
        # Normalize score (Reddit can have negative scores)
        normalized_score = max(0, score)
        
        return (
            normalized_score * settings.PRIORITIZATION_LIKE_WEIGHT +
            awards * 10 +
            replies * settings.PRIORITIZATION_REPLY_WEIGHT * 0.3
        )
    
    def save_feedback(
        self,
        comment: Dict,
        post_id: str,
        repo_full_name: Optional[str] = None
    ) -> Dict:
        """
        Save a Reddit comment as social feedback
        
        Args:
            comment: Comment dictionary from fetch_post_comments
            post_id: The parent post ID
            repo_full_name: Optional repository to associate with
        
        Returns:
            Saved feedback dictionary with ID
        """
        priority_score = self.calculate_priority_score(comment)
        
        feedback_data = {
            "platform": Platform.REDDIT.value,
            "post_id": post_id,
            "reply_id": comment.get("id"),
            "author_id": comment.get("author"),
            "author_username": comment.get("author"),
            "text": comment.get("text"),
            "likes": comment.get("score", 0),
            "replies": comment.get("replies_count", 0),
            "reposts": 0,  # Reddit doesn't have reposts
            "views": 0,
            "priority_score": priority_score,
            "status": FeedbackStatus.PENDING.value,
            "raw_json": comment,
            "created_at": comment.get("created_utc", datetime.utcnow()),
            "repo_full_name": repo_full_name,
            "source_url": comment.get("permalink"),
        }
        
        # Save to Firestore
        saved = social_feedback_repo.create(feedback_data)
        return saved
    
    def ingest_post_comments(
        self,
        post_url_or_id: str,
        repo_full_name: Optional[str] = None,
        limit: int = 50,
        min_score: int = 1
    ) -> List[Dict]:
        """
        Main ingestion method: fetch and save all comments from a Reddit post
        
        Args:
            post_url_or_id: Reddit post URL or ID
            repo_full_name: Optional repository to associate feedback with
            limit: Maximum comments to fetch
            min_score: Minimum score threshold for including comments
        
        Returns:
            List of saved feedback dictionaries
        """
        post_id = self.extract_post_id(post_url_or_id)
        if not post_id:
            return []
        
        comments = self.fetch_post_comments(post_url_or_id, limit=limit)
        
        saved_feedback = []
        for comment in comments:
            # Filter by minimum score
            if comment.get("score", 0) < min_score:
                continue
            
            # Check for duplicates
            existing = social_feedback_repo.get_by_reply_id(
                Platform.REDDIT.value, 
                comment.get("id")
            )
            if existing:
                continue
            
            saved = self.save_feedback(comment, post_id, repo_full_name)
            saved_feedback.append(saved)
        
        print(f"✓ Ingested {len(saved_feedback)} Reddit comments as feedback")
        return saved_feedback


# Singleton instance
reddit_service = RedditIngestionService()
