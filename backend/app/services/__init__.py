# Core services for simplified pipeline
from app.services.social_ingestion import SocialIngestionService
from app.services.prioritization import PrioritizationService
from app.services.embedding import EmbeddingService
from app.services.issue_synthesis import IssueSynthesisService
from app.services.github_integration import GitHubIntegrationService
from app.services.orchestration import OrchestrationService
from app.services.community_notification import CommunityNotificationService

# Platform-specific ingestion services
from app.services.reddit_ingestion import RedditIngestionService, reddit_service
from app.services.linkedin_ingestion import LinkedInIngestionService, linkedin_service
from app.services.manual_ingestion import ManualIngestionService, manual_service

__all__ = [
    "SocialIngestionService",
    "PrioritizationService",
    "EmbeddingService",
    "IssueSynthesisService",
    "GitHubIntegrationService",
    "OrchestrationService",
    "CommunityNotificationService",
    "RedditIngestionService",
    "reddit_service",
    "LinkedInIngestionService",
    "linkedin_service",
    "ManualIngestionService",
    "manual_service",
]

