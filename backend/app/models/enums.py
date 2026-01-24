from enum import Enum


class Platform(str, Enum):
    TWITTER = "twitter"
    REDDIT = "reddit"
    LINKEDIN = "linkedin"
    MANUAL = "manual"


class FeedbackStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    CLUSTERED = "clustered"
    IGNORED = "ignored"  # Low signal or spam
    PROCESSED = "processed"


class ClusterStatus(str, Enum):
    PENDING = "pending"
    ISSUE_SYNTHESIZED = "issue_synthesized"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    ISSUE_CREATED = "issue_created"
    REPO_ANALYZED = "repo_analyzed"
    CODE_GENERATED = "code_generated"
    PR_CREATED = "pr_created"
    REJECTED = "rejected"


class IssueStatus(str, Enum):
    DRAFT = "draft"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"
    REJECTED = "rejected"


class PRStatus(str, Enum):
    DRAFT = "draft"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    CODE_GENERATING = "code_generating"
    VERIFYING = "verifying"
    PR_CREATED = "pr_created"
    REJECTED = "rejected"
    MERGED = "merged"  # Only if manually merged by developer


