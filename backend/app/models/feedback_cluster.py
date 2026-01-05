from sqlalchemy import Column, String, Integer, Float, DateTime, Text, ARRAY, Enum as SQLEnum, Boolean
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.database import Base
from app.models.enums import ClusterStatus
import uuid


class FeedbackCluster(Base):
    __tablename__ = "feedback_clusters"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    feedback_ids = Column(ARRAY(String), nullable=False)  # SocialFeedback IDs
    average_priority_score = Column(Float, default=0.0)
    total_engagement = Column(Integer, default=0)
    
    # Synthesized issue data
    issue_title = Column(String)
    issue_description = Column(Text)
    expected_behavior = Column(Text)
    actual_behavior = Column(Text)
    representative_quotes = Column(ARRAY(Text))
    referenced_screenshots = Column(ARRAY(String))
    probable_affected_files = Column(ARRAY(String))
    
    # GitHub integration
    github_issue_number = Column(Integer)
    github_issue_url = Column(String)
    github_repo_full_name = Column(String)
    
    # Status
    status = Column(SQLEnum(ClusterStatus), default=ClusterStatus.PENDING)
    developer_approved = Column(Boolean, default=False)
    approved_at = Column(DateTime(timezone=True))
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))


