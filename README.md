# Echo - Community Feedback → GitHub PR Agent

AI-powered system that converts public community feedback (from X / LinkedIn) into GitHub Issues and Pull Requests, without auto-merging.

## Architecture

### Frontend
- **Next.js** (React) with Tailwind CSS
- Landing page with GitHub OAuth
- Developer dashboard for managing the pipeline

### Backend
- **Python FastAPI** - Core orchestration layer
- **PostgreSQL + pgvector** - Vector database for embeddings
- **Celery** - Async workers for background tasks

### AI & Agent Layer
- **Grok-1** - Text embeddings for semantic clustering
- **Grok-4-1-Fast-Reasoning** - Issue synthesis and multimodal reasoning
- **Grok-Code-Fast-1** - Test-first code generation

### Integrations
- **X API** - Social signal ingestion and notifications
- **GitHub OAuth** - Secure repository authorization
- **GitHub CLI (gh)** - Authenticated PR publishing
- **Docker** - Isolated sandbox execution

## Core Principles

✅ **Never auto-merge code**  
✅ **Never push directly to main**  
✅ **Always require human approval**  
✅ **Test-first development**  
✅ **Community decides priority**

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 14+ with pgvector extension
- Redis (for Celery)
- Docker (for sandbox execution)

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Configure .env with your API keys
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8080
npm run dev
```

### Database Setup

```bash
# Install pgvector extension
psql -U postgres -d echo -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

## User Flow

1. **Landing Page** - Black background with white tint, GitHub sign-up
2. **GitHub OAuth** - Authenticate and authorize repository access
3. **Repository Selection** - Choose which repo to use with Echo
4. **Dashboard** - Monitor feedback, review issues, approve PRs

## Pipeline Flow

1. **Social Signal Ingestion** - Monitor X/LinkedIn for replies
2. **Signal Prioritization** - Score and filter feedback
3. **Multimodal Clustering** - Group similar feedback using embeddings
4. **Issue Synthesis** - Generate structured GitHub issues
5. **Repository Analysis** - Detect language, framework, build system
6. **Test-First Code Generation** - Write failing tests, then implementation
7. **Automated Verification** - Run tests, build, lint in Docker sandbox
8. **Pull Request Creation** - Open PR (never auto-merge)
9. **Community Notification** - Notify users when feedback is implemented

## Environment Variables

See `backend/.env.example` and `frontend/.env.example` for required configuration.

## License

MIT
