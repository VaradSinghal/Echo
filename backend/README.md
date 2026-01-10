# Echo Backend

AI-powered system that converts social media feedback into GitHub Issues and PRs.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up Firebase:
   - Go to [Firebase Console](https://console.firebase.google.com/)
   - Create a new project or use an existing one
   - Go to Project Settings > Service Accounts
   - Click "Generate New Private Key" to download credentials JSON
   - Save the JSON file as `firebase-credentials.json` in the `backend/` directory
   - Or set `FIREBASE_CREDENTIALS_PATH` in `.env` to point to the file

3. Set up Pinecone:
   - Go to [Pinecone](https://app.pinecone.io/)
   - Create an account and get your API key
   - Create an index (or it will be auto-created on first use)
   - Set `PINECONE_API_KEY` in `.env`

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys:
# - FIREBASE_CREDENTIALS_PATH (path to Firebase service account JSON)
# - PINECONE_API_KEY (your Pinecone API key)
# - PINECONE_INDEX_NAME (default: echo-feedback-vectors)
# - PINECONE_DIMENSION (default: 1536 for OpenAI embeddings)
# - Other API keys (GitHub, Twitter, Grok, etc.)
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
- **Firebase Firestore** - Document database for structured data
- **Pinecone** - Vector database for embeddings and similarity search
- **Celery** - Async task queue (for background processing)
- **Docker** - Sandbox execution
- **Grok AI** - Embeddings, issue synthesis, code generation

## Database Migration from Supabase

This project has been migrated from Supabase (PostgreSQL + pgvector) to Firebase Firestore + Pinecone:

- **Firestore** stores all structured data (social feedback, clusters, issues, PRs, repository analyses)
- **Pinecone** stores vector embeddings for similarity search and clustering
- All SQLAlchemy models have been replaced with Firestore repositories
- Vector operations now use Pinecone instead of pgvector
