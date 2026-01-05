from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Union
from pydantic import field_validator, model_validator
from pathlib import Path
from urllib.parse import quote_plus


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
    
    # Database - Supabase
    DATABASE_URL: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_DB_PASSWORD: str = ""  # Database password from Supabase dashboard
    
    @model_validator(mode="after")
    def build_database_url(self):
        """Auto-construct DATABASE_URL from Supabase if not provided"""
        if not self.DATABASE_URL and self.SUPABASE_URL and self.SUPABASE_DB_PASSWORD:
            # Extract project ref from SUPABASE_URL (e.g., https://kwmijwoytsijbfylojsf.supabase.co)
            project_ref = self.SUPABASE_URL.replace("https://", "").replace(".supabase.co", "").replace("http://", "").strip()
            
            if not project_ref:
                print("⚠ Warning: Could not extract project reference from SUPABASE_URL")
                return self
            
            # URL encode the password to handle special characters
            encoded_password = quote_plus(self.SUPABASE_DB_PASSWORD)
            
            # Use direct connection (port 5432) - standard Supabase format
            # Format: postgresql://postgres:[PASSWORD]@db.[PROJECT_REF].supabase.co:5432/postgres
            # For connection pooling, get the exact URL from Supabase Dashboard > Settings > Database
            self.DATABASE_URL = f"postgresql://postgres:{encoded_password}@db.{project_ref}.supabase.co:5432/postgres"
            
            print(f"✓ Auto-constructed DATABASE_URL from Supabase credentials")
            print(f"  Project: {project_ref}")
            print(f"  Connection: db.{project_ref}.supabase.co:5432")
        
        elif self.DATABASE_URL and "@" in self.DATABASE_URL:
            # If DATABASE_URL is provided but password might not be encoded, try to fix it
            if "://postgres:" in self.DATABASE_URL or "://postgres." in self.DATABASE_URL:
                # Check if password needs encoding
                if "://postgres:" in self.DATABASE_URL:
                    parts = self.DATABASE_URL.split("://postgres:")
                    if len(parts) == 2:
                        rest = parts[1]
                        if "@" in rest:
                            password_part, host_part = rest.split("@", 1)
                            # Only encode if it looks like it needs encoding
                            if "%" not in password_part and any(c in password_part for c in ["@", "#", "$", "%", "&", "+", "="]):
                                encoded_password = quote_plus(password_part)
                                self.DATABASE_URL = f"postgresql://postgres:{encoded_password}@{host_part}"
        
        return self
    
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
    
    # Grok AI
    GROK_API_KEY: str
    GROK_BASE_URL: str = "https://api.x.ai/v1"
    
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


