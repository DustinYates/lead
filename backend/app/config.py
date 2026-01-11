"""Configuration settings for the application."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Gmail API Configuration
    gmail_client_id: str
    gmail_client_secret: str
    gmail_refresh_token: str
    gmail_user_email: str = "leads@yourdomain.com"
    
    # Gemini API
    gemini_api_key: str
    
    # Database
    database_url: str
    
    # API Configuration
    api_base_url: str = "http://localhost:8000"
    secret_key: str
    
    # Firebase Cloud Messaging
    fcm_server_key: Optional[str] = None
    fcm_project_id: Optional[str] = None
    
    # GCP Configuration
    gcp_project_id: str
    gcp_region: str = "us-central1"
    
    # Application Settings
    lead_score_threshold: float = 0.7
    email_poll_interval: int = 60
    log_level: str = "INFO"

    # Telnyx Configuration (global defaults, can be overridden per-tenant)
    telnyx_api_key: Optional[str] = None
    telnyx_phone_number: Optional[str] = None
    telnyx_messaging_profile_id: Optional[str] = None
    telnyx_webhook_secret: Optional[str] = None

    # Multi-tenancy Configuration
    encryption_key: Optional[str] = None  # Fernet key for encrypting tenant secrets
    require_api_key: bool = True
    default_tenant_slug: str = "default"

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()

