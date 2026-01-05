"""
Initialize pgvector extension in PostgreSQL
"""
from sqlalchemy import text
from app.db.database import engine


def init_pgvector():
    """Create pgvector extension if it doesn't exist"""
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()


if __name__ == "__main__":
    init_pgvector()
    print("pgvector extension initialized")

