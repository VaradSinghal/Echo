from sqlalchemy import Column, String, Integer, Float, DateTime, Text, ARRAY, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.database import Base
from app.models.enums import FeedbackStatus
import uuid


class SocialFeedback(Base):
    __tablename__ = "social_feedback"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    platform = Column(String, nullable=False)  # "twitter", "linkedin"
    post_id = Column(String, nullable=False)  # Original post ID
    reply_id = Column(String, nullable=False, unique=True)  # This reply's ID
    author_id = Column(String, nullable=False)
    author_username = Column(String, nullable=False)
    text = Column(Text)
    image_urls = Column(ARRAY(String))
    screenshot_urls = Column(ARRAY(String))
    
    # Engagement metrics
    likes = Column(Integer, default=0)
    replies = Column(Integer, default=0)
    reposts = Column(Integer, default=0)
    views = Column(Integer, default=0)
    
    # Priority score
    priority_score = Column(Float, default=0.0)
    
    # Embedding vector for clustering (stored as pgvector)
    embedding = Column(JSONB)  # Will use pgvector extension
    
    # Status
    status = Column(SQLEnum(FeedbackStatus), default=FeedbackStatus.PENDING)
    cluster_id = Column(String)  # Links to FeedbackCluster
    
    # Metadata
    raw_json = Column(JSONB)  # Store original unmodified response
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))


