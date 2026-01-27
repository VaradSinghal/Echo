from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Union
from pydantic import field_validator
from pathlib import Path


class Settings(BaseSettings):
    # Application
    SECRET_KEY: str
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: Union[str, List[str]] = "http://localhost:3000"
    ALLOWED_HOSTS: Union[str, List[str]] = "*"
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @field_validator("ALLOWED_HOSTS", mode="before")
    @classmethod
    def parse_allowed_hosts(cls, v):
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    # Firebase Configuration
    FIREBASE_CREDENTIALS_PATH: str = "./firebase-credentials.json"
    FIREBASE_CREDENTIALS_JSON: str = ""  # Base64 encoded JSON credentials (alternative to file path)
    
    # Pinecone Configuration
    PINECONE_API_KEY: str = ""
    PINECONE_ENVIRONMENT: str = "us-east-1"
    PINECONE_INDEX_NAME: str = "echo-feedback-gemini"
    PINECONE_DIMENSION: int = 768  # Vector dimension for Gemini text-embedding-004
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # GitHub
    GITHUB_CLIENT_ID: str
    GITHUB_CLIENT_SECRET: str
    GITHUB_REDIRECT_URI: str = "http://localhost:8080/api/v1/oauth/github/callback"
    GITHUB_WEBHOOK_SECRET: str = ""
    FRONTEND_URL: str = "http://localhost:3000"
    
    # X/Twitter
    TWITTER_API_KEY: str = ""
    TWITTER_API_SECRET: str = ""
    TWITTER_BEARER_TOKEN: str = ""
    TWITTER_ACCESS_TOKEN: str = ""
    TWITTER_ACCESS_TOKEN_SECRET: str = ""
    
    # Reddit
    REDDIT_CLIENT_ID: str = ""
    REDDIT_CLIENT_SECRET: str = ""
    REDDIT_USER_AGENT: str = "Echo/1.0 (Community Feedback Bot)"
    REDDIT_USERNAME: str = ""
    REDDIT_PASSWORD: str = ""
    
    # LinkedIn (web scraping - credentials optional)
    LINKEDIN_EMAIL: str = ""
    LINKEDIN_PASSWORD: str = ""
    
    # Grok AI
    GROK_API_KEY: str = ""
    GROK_BASE_URL: str = "https://api.x.ai/v1"

    # Gemini AI
    GEMINI_API_KEY: str = ""
    GEMINI_API_KEY_2: str = "" # Fresh key
    
    @property
    def ACTIVE_GEMINI_KEY(self) -> str:
        return self.GEMINI_API_KEY_2 or self.GEMINI_API_KEY

    GEMINI_EMBEDDING_MODEL: str = "models/text-embedding-004"
    GEMINI_VISION_MODEL: str = "gemini-1.5-flash"
    SYNTHESIS_MODEL: str = "models/gemini-2.5-flash" # Updated model choice

    # OpenAI AI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o" # Default to 4o for coding tasks

    
    # Sandbox
    SANDBOX_BASE_PATH: str = "/tmp/echo-sandbox"
    SANDBOX_MAX_RETRIES: int = 3
    SANDBOX_TIMEOUT_SECONDS: int = 300
    
    # Clustering
    CLUSTERING_SIMILARITY_THRESHOLD: float = 0.75
    CLUSTERING_MIN_CLUSTER_SIZE: int = 1
    
    # Prioritization
    PRIORITIZATION_MIN_SCORE: int = 10
    PRIORITIZATION_REPLY_WEIGHT: int = 10
    PRIORITIZATION_LIKE_WEIGHT: int = 2
    PRIORITIZATION_REPOST_WEIGHT: int = 5
    
    model_config = SettingsConfigDict(
        # Look for .env file in the backend directory
        # Path: backend/app/core/config.py -> backend/.env
        env_file=str((Path(__file__).parent.parent.parent / ".env").resolve()),
        case_sensitive=True,
        env_file_encoding="utf-8",
        extra="ignore",  # Ignore extra fields in .env
    )


settings = Settings()


