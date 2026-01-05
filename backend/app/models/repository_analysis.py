from sqlalchemy import Column, String, DateTime, ARRAY
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from app.db.database import Base
import uuid


class RepositoryAnalysis(Base):
    __tablename__ = "repository_analyses"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    repo_full_name = Column(String, nullable=False, unique=True)
    repo_url = Column(String)
    default_branch = Column(String, default="main")
    
    # Detected stack
    primary_language = Column(String)
    languages = Column(ARRAY(String))
    framework = Column(String)
    build_system = Column(String)  # maven, gradle, npm, etc.
    test_framework = Column(String)  # junit, jest, pytest, etc.
    package_manager = Column(String)
    
    # Project structure
    config_files = Column(JSONB)  # package.json, pom.xml, etc.
    source_directories = Column(ARRAY(String))
    test_directories = Column(ARRAY(String))
    
    # Dependencies
    dependencies = Column(JSONB)
    dev_dependencies = Column(JSONB)
    
    # Metadata
    analyzed_at = Column(DateTime(timezone=True), server_default=func.now())
    analysis_version = Column(String, default="1.0")


