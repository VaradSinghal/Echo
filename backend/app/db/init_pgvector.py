"""
Initialize pgvector extension in PostgreSQL
"""
from sqlalchemy import text
from app.db.database import engine


def init_pgvector():
    """Create pgvector extension if it doesn't exist"""
    from app.db.database import engine
    
    if not engine:
        print("⚠ Database engine not available. Skipping pgvector initialization.")
        return
    
    try:
        from sqlalchemy import text
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        print("✓ pgvector extension enabled")
    except Exception as e:
        print(f"⚠ Could not enable pgvector extension: {e}")
        print("  Note: Supabase should have pgvector pre-installed")


if __name__ == "__main__":
    init_pgvector()
    print("pgvector extension initialized")

