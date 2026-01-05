# Echo Pipeline Setup Guide

## Overview

The Echo pipeline processes social media feedback through the following stages:

1. **Social Signal Ingestion** - Fetches replies from X/Twitter posts
2. **Signal Prioritization** - Scores and filters feedback based on engagement
3. **Multimodal Clustering** - Groups similar feedback using embeddings
4. **Issue Synthesis** - Generates structured GitHub issues from clusters
5. **Repository Analysis** - Detects language, framework, and build system
6. **Test-First Code Generation** - Writes failing tests, then implementation
7. **Automated Verification** - Runs tests, build, and lint in Docker
8. **Pull Request Creation** - Opens PRs (never auto-merges)

## Prerequisites

1. **Database**: Supabase PostgreSQL with pgvector extension
2. **Redis**: For Celery task queue
3. **Docker**: For sandbox execution (optional, but recommended)
4. **GitHub CLI**: For PR creation (optional, falls back to API)
5. **Twitter API Keys**: For social media ingestion

## Configuration

### Environment Variables

Ensure your `backend/.env` has:

```env
# Database
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_DB_PASSWORD=your_password
DATABASE_URL=postgresql://postgres:password@db.project.supabase.co:5432/postgres

# Redis
REDIS_URL=redis://localhost:6379/0

# GitHub OAuth
GITHUB_CLIENT_ID=your_client_id
GITHUB_CLIENT_SECRET=your_secret
GITHUB_REDIRECT_URI=http://localhost:8080/api/v1/oauth/github/callback

# Twitter API
TWITTER_API_KEY=your_key
TWITTER_API_SECRET=your_secret
TWITTER_BEARER_TOKEN=your_bearer_token
TWITTER_ACCESS_TOKEN=your_access_token
TWITTER_ACCESS_TOKEN_SECRET=your_access_token_secret

# Grok AI
GROK_API_KEY=your_grok_key
GROK_BASE_URL=https://api.x.ai/v1

# Sandbox
SANDBOX_BASE_PATH=/tmp/echo-sandbox
```

## Starting Services

### 1. Start Redis

```bash
# Windows (using Docker)
docker run -d -p 6379:6379 redis:alpine

# Or install Redis directly
```

### 2. Start Celery Worker

```bash
cd backend
celery -A app.celery_app worker --loglevel=info --concurrency=2
```

**Note**: Use `--concurrency=2` on Windows to avoid memory issues.

### 3. Start FastAPI Backend

```bash
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

### 4. Start Frontend

```bash
cd frontend
npm run dev
```

## Using the Pipeline

### 1. Monitor a Social Media Post

**API Endpoint**: `POST /api/v1/social/monitor`

```json
{
  "post_id": "1234567890",  // Twitter/X post ID
  "platform": "twitter",
  "repo_full_name": "owner/repo"
}
```

This will:
- Fetch all replies to the post
- Prioritize feedback based on engagement
- Cluster similar feedback
- Synthesize GitHub issues

### 2. View Ingested Feedback

**API Endpoint**: `GET /api/v1/social/feedback`

Returns list of all ingested feedback with priority scores.

### 3. Approve Issue Creation

**API Endpoint**: `POST /api/v1/issues/{cluster_id}/approve`

Creates a GitHub issue from a synthesized cluster.

### 4. Generate PR

**API Endpoint**: `POST /api/v1/pull-requests/generate`

Generates test-first code and creates a PR (requires approval).

## Pipeline Flow

```
Social Post → Ingest Replies → Prioritize → Cluster → Synthesize Issue
                                                              ↓
                                                         [Approval Gate]
                                                              ↓
Repository Analysis → Generate Tests → Generate Code → Verify → Create PR
                                                              ↓
                                                         [Approval Gate]
                                                              ↓
                                                         PR Created
```

## Troubleshooting

### Twitter API Issues

- Ensure you have Twitter API v2 access
- `search_recent_tweets` requires Academic Research access for full conversation search
- Check API rate limits

### Docker Issues

- Ensure Docker Desktop is running
- Check Docker daemon is accessible
- Verify sufficient memory allocated to Docker

### Database Issues

- Verify Supabase connection string
- Ensure pgvector extension is enabled
- Check database password encoding (special characters)

### Celery Worker Issues

- Reduce concurrency if memory errors occur
- Check Redis connection
- Verify all dependencies are installed

## Testing

### Test Social Ingestion

```python
from app.services.social_ingestion import SocialIngestionService
from app.db.database import SessionLocal

db = SessionLocal()
service = SocialIngestionService()
replies = await service.fetch_replies_to_post("tweet_id", "twitter")
```

### Test Clustering

```python
from app.services.clustering import ClusteringService
from app.db.database import SessionLocal

db = SessionLocal()
service = ClusteringService()
clusters = await service.create_clusters(feedback_list, db)
```

## Notes

- **Never auto-merges**: All PRs require manual approval
- **Test-first**: Tests are generated before implementation
- **Retry limit**: Maximum 3 retries for verification
- **Sandbox isolation**: All code execution happens in Docker

