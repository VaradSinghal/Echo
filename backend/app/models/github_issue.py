from sqlalchemy import Column, String, Integer, DateTime, Text, ARRAY, Enum as SQLEnum, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.database import Base
from app.models.enums import IssueStatus
import uuid


class GitHubIssue(Base):
    __tablename__ = "github_issues"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    cluster_id = Column(String, ForeignKey("feedback_clusters.id"))
    repo_full_name = Column(String, nullable=False)  # owner/repo
    issue_number = Column(Integer)
    issue_url = Column(String)
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    
    # Links to original feedback
    social_feedback_ids = Column(ARRAY(String))
    social_thread_urls = Column(ARRAY(String))
    
    # Status
    status = Column(SQLEnum(IssueStatus), default=IssueStatus.DRAFT)
    developer_approved = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


