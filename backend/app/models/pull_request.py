from sqlalchemy import Column, String, Integer, Float, DateTime, Text, ARRAY, Enum as SQLEnum, Boolean
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.database import Base
from app.models.enums import PRStatus
import uuid


class PullRequest(Base):
    __tablename__ = "pull_requests"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    cluster_id = Column(String)
    issue_id = Column(String)
    repo_full_name = Column(String, nullable=False)
    pr_number = Column(Integer)
    pr_url = Column(String)
    branch_name = Column(String)  # echo/feedback-<id>
    title = Column(String)
    description = Column(Text)
    
    # Implementation details
    implementation_plan = Column(Text)
    modified_files = Column(ARRAY(String))
    test_files = Column(ARRAY(String))
    
    # Verification results
    verification_result = Column(JSONB)
    retry_count = Column(Integer, default=0)
    build_output = Column(Text)
    test_output = Column(Text)
    lint_output = Column(Text)
    
    # Confidence metrics
    confidence_score = Column(Float, default=0.0)
    tests_passing = Column(Boolean, default=False)
    build_passing = Column(Boolean, default=False)
    lint_passing = Column(Boolean, default=False)
    
    # Status - NEVER auto-merge
    status = Column(SQLEnum(PRStatus), default=PRStatus.DRAFT)
    developer_approved = Column(Boolean, default=False)
    approved_at = Column(DateTime(timezone=True))
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


