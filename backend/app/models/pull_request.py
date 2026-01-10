# This model is deprecated - use app.db.repositories.pull_request_repo instead
from app.models.enums import PRStatus
from datetime import datetime
import uuid


class PullRequest:
    """Deprecated - Use Firestore repositories instead"""
    def __init__(self, **kwargs):
        self.id = kwargs.get('id', str(uuid.uuid4()))
        self.cluster_id = kwargs.get('cluster_id')
        self.issue_id = kwargs.get('issue_id')
        self.repo_full_name = kwargs.get('repo_full_name', '')
        self.pr_number = kwargs.get('pr_number')
        self.pr_url = kwargs.get('pr_url')
        self.branch_name = kwargs.get('branch_name')
        self.title = kwargs.get('title')
        self.description = kwargs.get('description')
        self.implementation_plan = kwargs.get('implementation_plan')
        self.modified_files = kwargs.get('modified_files', [])
        self.test_files = kwargs.get('test_files', [])
        self.verification_result = kwargs.get('verification_result', {})
        self.retry_count = kwargs.get('retry_count', 0)
        self.build_output = kwargs.get('build_output')
        self.test_output = kwargs.get('test_output')
        self.lint_output = kwargs.get('lint_output')
        self.confidence_score = kwargs.get('confidence_score', 0.0)
        self.tests_passing = kwargs.get('tests_passing', False)
        self.build_passing = kwargs.get('build_passing', False)
        self.lint_passing = kwargs.get('lint_passing', False)
        self.status = kwargs.get('status', PRStatus.DRAFT)
        self.developer_approved = kwargs.get('developer_approved', False)
        self.approved_at = kwargs.get('approved_at')
        self.created_at = kwargs.get('created_at', datetime.utcnow())
        self.updated_at = kwargs.get('updated_at')


