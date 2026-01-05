from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

Base = declarative_base()
engine = None
SessionLocal = None

# Only create engine if DATABASE_URL is provided and not empty
if settings.DATABASE_URL and settings.DATABASE_URL.strip():
    try:
        engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            connect_args={"connect_timeout": 10}  # 10 second timeout
        )
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    except Exception as e:
        print(f"⚠ Warning: Could not create database engine: {e}")
        engine = None
        SessionLocal = None
else:
    print("⚠ Warning: DATABASE_URL is not set. Database features will be disabled.")


async def init_db():
    """Initialize database and create tables"""
    if not engine:
        print("⚠ Database engine not available. Skipping database initialization.")
        return
    
    try:
        # Import all models to ensure they're registered
        from app.models import social_feedback, feedback_cluster, github_issue, pull_request, repository_analysis
        from sqlalchemy import text
        from app.db.init_pgvector import init_pgvector
        
        # Test connection first
        with engine.begin() as conn:
            conn.execute(text("SELECT 1"))
        
        # Enable pgvector extension (Supabase has it pre-installed)
        init_pgvector()
        
        # Create tables
        Base.metadata.create_all(bind=engine)
        print("✓ Database initialized successfully")
    except Exception as e:
        print(f"⚠ Warning: Could not initialize database: {e}")
        print("  The application will start, but database features will not work.")
        print("  To fix:")
        print("    1. Verify your Supabase connection string in .env")
        print("    2. Check that your Supabase project is active")
        print("    3. Ensure DATABASE_URL is correctly formatted")


def get_db():
    """Dependency for getting database session"""
    if not SessionLocal:
        raise Exception("Database is not configured. Please set DATABASE_URL in .env")
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


