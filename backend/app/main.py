from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv

from app.core.config import settings
from app.api.v1 import router as api_router
from app.db.database import init_db

# Load .env from backend directory
backend_dir = Path(__file__).parent.parent
env_path = backend_dir / ".env"
load_dotenv(dotenv_path=env_path)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        await init_db()
    except Exception as e:
        print(f"⚠ Database initialization failed: {e}")
        print("  Continuing without database connection...")
    
    # Initialize Pinecone (non-blocking, runs in background)
    try:
        from app.services.pinecone_service import pinecone_service
        # Run initialization in executor to avoid blocking
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, pinecone_service._initialize)
    except Exception as e:
        print(f"⚠ Pinecone initialization failed: {e}")
        print("  Continuing without vector database...")
    
    yield
    # Shutdown
    pass


app = FastAPI(
    title="Echo API",
    description="AI-powered system that converts social media feedback into GitHub Issues and PRs",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS
)

# Include routers
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "name": "Echo API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


