# Echo Backend

AI-powered system that converts social media feedback into GitHub Issues and PRs.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up PostgreSQL with pgvector:
```bash
# Install pgvector extension
CREATE EXTENSION vector;
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys
```

4. Run database migrations:
```bash
alembic upgrade head
```

5. Start the server:
```bash
uvicorn app.main:app --reload
```

## API Endpoints

- `GET /` - Health check
- `GET /health` - Health status
- `POST /api/v1/social/fetch-replies` - Fetch social media replies
- `POST /api/v1/clusters/cluster` - Cluster feedback
- `POST /api/v1/orchestration/process-feedback` - Process feedback pipeline
- `POST /api/v1/orchestration/generate-pr` - Generate PR from cluster

## Architecture

- **FastAPI** - Web framework
- **PostgreSQL + pgvector** - Database with vector search
- **Celery** - Async task queue (for background processing)
- **Docker** - Sandbox execution
- **Grok AI** - Embeddings, issue synthesis, code generation

