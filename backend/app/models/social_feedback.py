# This model is deprecated - use app.db.repositories.social_feedback_repo instead
# Kept for backwards compatibility only
from app.models.enums import FeedbackStatus
from datetime import datetime
from typing import Optional, List
import uuid


class SocialFeedback:
    """Deprecated - Use Firestore repositories instead"""
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self.platform = kwargs.get('platform', '')
        self.post_id = kwargs.get('post_id', '')
        self.reply_id = kwargs.get('reply_id', '')
        self.author_id = kwargs.get('author_id', '')
        self.author_username = kwargs.get('author_username', '')
        self.text = kwargs.get('text')
        self.image_urls = kwargs.get('image_urls', [])
        self.screenshot_urls = kwargs.get('screenshot_urls', [])
        self.likes = kwargs.get('likes', 0)
        self.replies = kwargs.get('replies', 0)
        self.reposts = kwargs.get('reposts', 0)
        self.views = kwargs.get('views', 0)
        self.priority_score = kwargs.get('priority_score', 0.0)
        self.embedding = kwargs.get('embedding')
        self.status = kwargs.get('status', FeedbackStatus.PENDING)
        self.cluster_id = kwargs.get('cluster_id')
        self.raw_json = kwargs.get('raw_json', {})
        self.created_at = kwargs.get('created_at', datetime.utcnow())
        self.processed_at = kwargs.get('processed_at')


