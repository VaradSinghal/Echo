from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

Base = declarative_base()
engine = None
SessionLocal = None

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
        error_msg = str(e).lower()
        print(f"⚠ Warning: Could not initialize database: {e}")
        print("  The application will start, but database features will not work.")
        print("  To fix:")
        print("    1. Go to Supabase Dashboard > Settings > Database")
        print("    2. Copy the 'Connection string' (use 'Connection pooling' or 'Direct connection')")
        print("    3. Update DATABASE_URL in backend/.env with the exact connection string")
        print("    4. Make sure your Supabase project is active (not paused)")
        if "could not translate host name" in error_msg or "name or service not known" in error_msg:
            print("    5. DNS resolution failed - your project might be paused or connection string is incorrect")
            print("    6. Try using the connection pooler URL format from Supabase dashboard")


def get_db():
    """Dependency for getting database session"""
    if not SessionLocal:
        raise Exception("Database is not configured. Please set DATABASE_URL in .env")
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


