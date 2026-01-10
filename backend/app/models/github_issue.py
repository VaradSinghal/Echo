# This model is deprecated - use app.db.repositories.github_issue_repo instead
from app.models.enums import IssueStatus
from datetime import datetime
import uuid


class GitHubIssue:
    """Deprecated - Use Firestore repositories instead"""
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self.cluster_id = kwargs.get('cluster_id')
        self.repo_full_name = kwargs.get('repo_full_name', '')
        self.issue_number = kwargs.get('issue_number')
        self.issue_url = kwargs.get('issue_url')
        self.title = kwargs.get('title', '')
        self.body = kwargs.get('body', '')
        self.social_feedback_ids = kwargs.get('social_feedback_ids', [])
        self.social_thread_urls = kwargs.get('social_thread_urls', [])
        self.status = kwargs.get('status', IssueStatus.DRAFT)
        self.developer_approved = kwargs.get('developer_approved', False)
        self.created_at = kwargs.get('created_at', datetime.utcnow())
        self.updated_at = kwargs.get('updated_at')


