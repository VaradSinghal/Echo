# This model is deprecated - use app.db.repositories.feedback_cluster_repo instead
from app.models.enums import ClusterStatus
from datetime import datetime
import uuid


class FeedbackCluster:
    """Deprecated - Use Firestore repositories instead"""
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self.feedback_ids = kwargs.get('feedback_ids', [])
        self.average_priority_score = kwargs.get('average_priority_score', 0.0)
        self.total_engagement = kwargs.get('total_engagement', 0)
        self.issue_title = kwargs.get('issue_title')
        self.issue_description = kwargs.get('issue_description')
        self.expected_behavior = kwargs.get('expected_behavior')
        self.actual_behavior = kwargs.get('actual_behavior')
        self.representative_quotes = kwargs.get('representative_quotes', [])
        self.referenced_screenshots = kwargs.get('referenced_screenshots', [])
        self.probable_affected_files = kwargs.get('probable_affected_files', [])
        self.github_issue_number = kwargs.get('github_issue_number')
        self.github_issue_url = kwargs.get('github_issue_url')
        self.github_repo_full_name = kwargs.get('github_repo_full_name')
        self.status = kwargs.get('status', ClusterStatus.PENDING)
        self.developer_approved = kwargs.get('developer_approved', False)
        self.approved_at = kwargs.get('approved_at')
        self.created_at = kwargs.get('created_at', datetime.utcnow())
        self.processed_at = kwargs.get('processed_at')


