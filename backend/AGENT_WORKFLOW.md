# Echo Agent Workflow - Complete Guide

## Overview

Echo is an AI-powered agent that converts social media feedback into GitHub Issues and Pull Requests. Here's how it works when someone logs in through GitHub.

---

## 🔐 Step 1: GitHub Authentication Flow

### 1.1 User Clicks "Continue with GitHub"
- User visits the landing page (`/`)
- Clicks the "Continue with GitHub" button
- Frontend redirects to: `GET /api/v1/oauth/github/authorize`

### 1.2 OAuth Authorization
- Backend generates a secure `state` token
- Redirects user to GitHub OAuth page with:
  - `client_id`: Your GitHub OAuth App ID
  - `redirect_uri`: Callback URL
  - `scope`: `repo,user:email` (read/write access to repos)
  - `state`: Security token

### 1.3 GitHub Callback
- User authorizes on GitHub
- GitHub redirects to: `GET /api/v1/oauth/github/callback?code=xxx&state=xxx`
- Backend:
  1. Verifies `state` token (prevents CSRF attacks)
  2. Exchanges `code` for `access_token` via GitHub API
  3. Fetches user info (username, email, avatar)
  4. Sets `github_token` cookie (HttpOnly, 30 days)
  5. Redirects to `/repos/select`

### 1.4 Repository Selection
- User sees their GitHub repositories
- Selects which repos to connect to Echo
- Clicks "Connect"
- Frontend calls: `POST /api/v1/repositories` for each selected repo
- Backend:
  1. Verifies user has access to the repo
  2. Creates/updates `repository_analysis` document in Firestore
  3. Stores connection timestamp
- User redirected to `/dashboard`

---

## 🤖 Step 2: Agent Processing Pipeline

Once repositories are connected, the agent can process social media feedback. Here's the complete workflow:

### 2.1 Social Media Monitoring Setup

**API Endpoint**: `POST /api/v1/social/monitor`

```json
{
  "post_id": "1234567890",      // Twitter/X post ID
  "platform": "twitter",
  "repo_full_name": "owner/repo"
}
```

**What Happens**:
1. Agent stores the post ID and repository mapping
2. Agent can now monitor this post for replies

### 2.2 Social Feedback Ingestion

**Service**: `SocialIngestionService.ingest_post_replies()`

**Process**:
1. **Fetch Replies**: Uses Twitter API to get all replies to the monitored post
2. **Extract Data**: For each reply, extracts:
   - Text content
   - Author username
   - Likes, replies, reposts, views
   - Images/screenshots (if any)
   - Timestamp
3. **Save to Database**: Stores each reply as a `SocialFeedback` document in Firestore
4. **Status**: Marked as `PENDING`

**Example Data Stored**:
```json
{
  "id": "feedback_123",
  "platform": "twitter",
  "post_id": "1234567890",
  "author_username": "@developer",
  "text": "The dark mode toggle doesn't work on mobile",
  "likes": 45,
  "replies": 3,
  "reposts": 12,
  "status": "PENDING",
  "priority_score": 0.0,
  "created_at": "2024-01-15T10:30:00Z"
}
```

### 2.3 Embedding Generation & Vector Storage

**Service**: `EmbeddingService.generate_text_embedding()`

**Process**:
1. **Generate Embeddings**: Uses Grok AI to create vector embeddings for each feedback text
2. **Store in Pinecone**: Saves embeddings to Pinecone vector database with metadata:
   - Feedback ID
   - Text (truncated)
   - Platform
   - Timestamp
3. **Update Feedback**: Links embedding to feedback document

**Why**: Enables similarity search and clustering of similar feedback

### 2.4 Feedback Prioritization

**Service**: `PrioritizationService.prioritize_feedback()`

**Process**:
1. **Calculate Priority Score**: Based on:
   - Likes (weight: 1.0)
   - Replies (weight: 0.5)
   - Reposts (weight: 0.3)
   - Views (weight: 0.1)
   - Formula: `score = (likes × 1.0) + (replies × 0.5) + (reposts × 0.3) + (views × 0.1)`

2. **Filter Spam**: Removes feedback that:
   - Contains spam keywords
   - Has suspicious patterns
   - Is from blocked users

3. **Remove Duplicates**: Uses text similarity to detect duplicate feedback

4. **Filter Low Priority**: Only keeps feedback with:
   - Priority score > threshold (default: 5.0)
   - OR high engagement (likes > 10)

5. **Update Status**: Marks as `PROCESSING`

**Result**: List of high-quality, unique, high-priority feedback

### 2.5 Clustering Similar Feedback

**Service**: `ClusteringService.create_clusters()`

**Process**:
1. **Get Embeddings**: Retrieves all feedback embeddings from Pinecone
2. **Calculate Similarity**: Uses cosine similarity to find similar feedback
3. **DBSCAN Clustering**: Groups similar feedback into clusters
   - Similarity threshold: 0.75 (configurable)
   - Min cluster size: 2 feedback items
4. **Create Clusters**: For each cluster:
   - Calculates average priority score
   - Sums total engagement
   - Links all feedback IDs
   - Status: `PENDING`

**Example Cluster**:
```json
{
  "id": "cluster_456",
  "feedback_ids": ["feedback_123", "feedback_124", "feedback_125"],
  "average_priority_score": 42.5,
  "total_engagement": 120,
  "status": "PENDING"
}
```

### 2.6 Issue Synthesis

**Service**: `IssueSynthesisService.synthesize_issue()`

**Process**:
1. **Gather Context**: Collects all feedback in the cluster
2. **AI Synthesis**: Uses Grok AI to generate structured GitHub issue:
   - **Title**: Clear, concise issue title
   - **Description**: Detailed problem description
   - **Expected Behavior**: What should happen
   - **Actual Behavior**: What currently happens
   - **Affected Files**: Files that might need changes
   - **Priority**: High/Medium/Low
   - **Labels**: Suggested labels

3. **Store Issue Data**: Saves to cluster document (not yet created on GitHub)
4. **Update Status**: Cluster status → `ISSUE_SYNTHESIZED`

**Example Synthesized Issue**:
```json
{
  "title": "Dark mode toggle not working on mobile devices",
  "description": "Users report that the dark mode toggle button does not respond when tapped on mobile devices...",
  "expected_behavior": "Tapping the dark mode toggle should switch between light and dark themes",
  "actual_behavior": "Button appears to be tapped but theme does not change",
  "affected_files": ["src/components/ThemeToggle.tsx", "src/hooks/useTheme.ts"],
  "priority": "high",
  "labels": ["bug", "mobile", "ui"]
}
```

### 2.7 Developer Approval (Manual Gate)

**API Endpoint**: `POST /api/v1/issues/{cluster_id}/approve`

**Process**:
1. Developer reviews synthesized issue in dashboard
2. Can approve or reject
3. If approved:
   - Status → `APPROVED`
   - Issue is created on GitHub

### 2.8 GitHub Issue Creation

**Service**: `GitHubIntegrationService.create_issue()`

**Process**:
1. **Create Issue**: Uses GitHub API to create issue:
   - Title: From synthesized issue
   - Body: Formatted markdown with description, expected/actual behavior
   - Labels: Applied automatically
2. **Store Issue**: Saves to `GitHubIssue` document:
   - Issue number
   - Issue URL
   - Status: `CREATED`
   - Links to cluster and feedback
3. **Update Cluster**: Status → `ISSUE_CREATED`

### 2.9 Repository Analysis

**Service**: `RepositoryAnalysisService.analyze_repository()`

**Process**:
1. **Clone Repository**: Clones repo to sandbox
2. **Detect Language**: Identifies primary programming language
3. **Detect Framework**: Identifies framework (React, Vue, Django, etc.)
4. **Detect Build System**: Identifies build tool (npm, yarn, pip, etc.)
5. **Detect Test Framework**: Identifies testing framework (Jest, pytest, etc.)
6. **Map Structure**: Identifies:
   - Source directories
   - Test directories
   - Config files
   - Dependencies

**Stored Analysis**:
```json
{
  "repo_full_name": "owner/repo",
  "primary_language": "TypeScript",
  "framework": "React",
  "build_system": "npm",
  "test_framework": "Jest",
  "source_directories": ["src/", "components/"],
  "test_directories": ["__tests__/", "tests/"],
  "dependencies": {...}
}
```

### 2.10 Code Generation (Test-First)

**Service**: `CodeGenerationService.generate_code()`

**Process**:
1. **Generate Failing Test**: Uses Grok AI to write a test that:
   - Describes the expected behavior
   - Currently fails (because bug exists)
   - Is specific and clear

2. **Generate Implementation**: Uses Grok AI to write code that:
   - Makes the test pass
   - Fixes the issue
   - Follows repository patterns
   - Includes comments

3. **Store Code**: Saves generated code to `PullRequest` document

### 2.11 Automated Verification

**Service**: `VerificationService.verify_implementation()`

**Process**:
1. **Create Sandbox**: Spins up Docker container
2. **Clone Repository**: Clones repo into sandbox
3. **Apply Changes**: Applies generated code changes
4. **Run Tests**: Executes test suite
   - ✅ Tests Passing: All tests pass
   - ❌ Tests Failing: Some tests fail
5. **Run Build**: Executes build command
   - ✅ Build Passing: Build succeeds
   - ❌ Build Failing: Build fails
6. **Run Linter**: Executes linter
   - ✅ Lint Passing: No lint errors
   - ❌ Lint Failing: Lint errors found

7. **Calculate Confidence**: Based on:
   - Tests: 50% weight
   - Build: 30% weight
   - Lint: 20% weight
   - Formula: `confidence = (tests × 0.5) + (build × 0.3) + (lint × 0.2)`

8. **Store Results**: Updates PR document with verification results

### 2.12 Pull Request Creation

**Service**: `PRCreationService.create_pull_request()`

**Process**:
1. **Create Branch**: Creates feature branch: `echo/feedback-{cluster_id}`
2. **Commit Changes**: Commits generated code with descriptive message
3. **Push Branch**: Pushes to GitHub
4. **Create PR**: Uses GitHub API to create PR:
   - Title: From issue title
   - Body: Includes issue description, changes, verification results
   - Base: `main` (or default branch)
   - Head: Feature branch
5. **Store PR**: Saves to `PullRequest` document:
   - PR number
   - PR URL
   - Status: `PR_CREATED`
   - Confidence score
   - Test/build/lint status
6. **Update Issue**: Links PR to issue
7. **Update Cluster**: Status → `PR_CREATED`

**⚠️ Important**: PRs are NEVER auto-merged. They always require manual review and approval.

### 2.13 Community Notification

**Service**: `CommunityNotificationService.notify_users()`

**Process**:
1. **Get Feedback Authors**: Extracts usernames from original feedback
2. **Send DMs**: Sends direct messages (Twitter/X) to users:
   - "Your feedback has been implemented!"
   - Link to PR
   - Thank you message
3. **Update Status**: Marks notifications as sent

### 2.14 Issue Closure

**Service**: `GitHubIntegrationService.close_issue()`

**Process**:
1. **Close Issue**: When PR is merged (manually by developer):
   - Closes associated GitHub issue
   - Adds comment: "Fixed in PR #X"
2. **Update Status**: Issue status → `CLOSED`

---

## 📊 Complete Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│ 1. USER LOGS IN VIA GITHUB                                  │
│    → OAuth Flow → Token Stored in Cookie                     │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. USER CONNECTS REPOSITORIES                               │
│    → Select Repos → Verify Access → Store in Firestore      │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. MONITOR SOCIAL MEDIA POST                                │
│    POST /api/v1/social/monitor                              │
│    → Store Post ID + Repository Mapping                      │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. INGEST FEEDBACK                                          │
│    → Fetch Replies from Twitter                              │
│    → Extract: text, likes, author, images                    │
│    → Save to Firestore (status: PENDING)                     │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. GENERATE EMBEDDINGS                                      │
│    → Use Grok AI to create vector embeddings                 │
│    → Store in Pinecone for similarity search                 │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 6. PRIORITIZE FEEDBACK                                      │
│    → Calculate priority score (likes, replies, etc.)         │
│    → Filter spam and duplicates                              │
│    → Keep only high-priority feedback                        │
│    → Update status: PROCESSING                               │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 7. CLUSTER SIMILAR FEEDBACK                                 │
│    → Use DBSCAN clustering on embeddings                     │
│    → Group similar feedback together                         │
│    → Create FeedbackCluster documents                        │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 8. SYNTHESIZE GITHUB ISSUE                                  │
│    → Use Grok AI to create structured issue                 │
│    → Title, description, expected/actual behavior            │
│    → Store in cluster (status: ISSUE_SYNTHESIZED)            │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 9. DEVELOPER APPROVAL GATE                                  │
│    → Developer reviews issue in dashboard                    │
│    → Approve or reject                                       │
│    POST /api/v1/issues/{cluster_id}/approve                  │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 10. CREATE GITHUB ISSUE                                     │
│     → Use GitHub API to create issue                         │
│     → Store issue number and URL                            │
│     → Link to cluster and feedback                           │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 11. ANALYZE REPOSITORY                                      │
│     → Clone repo to sandbox                                 │
│     → Detect: language, framework, build system             │
│     → Map: source dirs, test dirs, dependencies             │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 12. GENERATE CODE (TEST-FIRST)                              │
│     → Write failing test                                    │
│     → Write implementation to make test pass                 │
│     → Follow repository patterns                             │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 13. VERIFY IMPLEMENTATION                                   │
│     → Run in Docker sandbox                                 │
│     → Execute: tests, build, linter                         │
│     → Calculate confidence score                            │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 14. CREATE PULL REQUEST                                     │
│     → Create feature branch                                 │
│     → Commit and push changes                               │
│     → Create PR on GitHub                                   │
│     → Store PR number and URL                               │
│     ⚠️ NEVER auto-merges - requires manual approval         │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 15. NOTIFY COMMUNITY                                        │
│     → Send DMs to feedback authors                          │
│     → "Your feedback has been implemented!"                  │
│     → Link to PR                                             │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│ 16. DEVELOPER MERGES PR (MANUAL)                            │
│     → Developer reviews and merges PR                        │
│     → Issue automatically closed                            │
│     → Status: COMPLETED                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔑 Key Features

### Security
- ✅ OAuth 2.0 authentication
- ✅ State token for CSRF protection
- ✅ HttpOnly cookies for token storage
- ✅ Repository access verification

### AI-Powered
- ✅ Grok AI for embeddings, issue synthesis, code generation
- ✅ Vector similarity search (Pinecone)
- ✅ Clustering similar feedback
- ✅ Test-first code generation

### Quality Assurance
- ✅ Automated test execution
- ✅ Build verification
- ✅ Lint checking
- ✅ Confidence scoring
- ✅ Docker sandbox isolation

### Developer Control
- ✅ Manual approval gates
- ✅ Never auto-merges PRs
- ✅ Full visibility in dashboard
- ✅ Can reject at any stage

### Community Engagement
- ✅ Notifies users when feedback is implemented
- ✅ Links back to original feedback
- ✅ Transparent process

---

## 📝 API Endpoints Summary

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/oauth/github/authorize` | GET | Start OAuth flow |
| `/oauth/github/callback` | GET | Handle OAuth callback |
| `/repositories` | POST | Connect repository |
| `/repositories` | GET | List connected repos |
| `/social/monitor` | POST | Monitor social media post |
| `/social/feedback` | GET | List ingested feedback |
| `/issues` | GET | List all issues |
| `/issues/{id}/approve` | POST | Approve issue creation |
| `/pull-requests` | GET | List all PRs |
| `/repositories/{repo}/activity` | GET | Get repo activity |

---

## 🎯 Example Scenario

1. **Developer posts on Twitter**: "Just shipped v2.0 of my app! 🚀"
2. **User replies**: "The dark mode toggle doesn't work on mobile 😞" (gets 45 likes)
3. **Echo ingests**: Saves reply as feedback
4. **Echo prioritizes**: High priority (45 likes)
5. **Echo clusters**: Groups with 2 similar feedback
6. **Echo synthesizes**: Creates GitHub issue
7. **Developer approves**: Issue created on GitHub
8. **Echo generates code**: Test-first implementation
9. **Echo verifies**: Tests pass, build passes, lint passes (confidence: 95%)
10. **Echo creates PR**: Opens PR on GitHub
11. **Developer reviews**: Reviews and merges PR
12. **Echo notifies user**: "Your feedback has been implemented! 🎉"
13. **Issue closed**: Automatically closed when PR merged

---

## 🔧 Configuration

All settings are in `backend/.env`:

- **GitHub**: OAuth credentials
- **Twitter**: API keys for ingestion
- **Grok AI**: API key for AI operations
- **Firebase**: Credentials for Firestore
- **Pinecone**: API key for vector storage
- **Redis**: For Celery task queue

---

This is how Echo transforms social media feedback into actionable code changes! 🚀
