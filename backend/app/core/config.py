from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional
import secrets


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "CodeSentinel AI"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_SECRET_KEY: str = secrets.token_urlsafe(32)
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    # Firebase
    FIREBASE_PROJECT_ID: str = "main-project-12914"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://codesentinel:codesentinel@localhost:5432/codesentinel"
    SYNC_DATABASE_URL: str = "postgresql://codesentinel:codesentinel@localhost:5432/codesentinel"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # JWT
    JWT_SECRET_KEY: str = secrets.token_urlsafe(32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # GitHub OAuth
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_REDIRECT_URI: str = "http://localhost:8000/api/github/callback"

    # AI Provider
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-haiku-20240307"
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_MODEL: str = "deepseek-chat"
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"

    # Encryption
    ENCRYPTION_KEY: str = ""

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    # SMTP (optional — for sending work-done emails)
    SMTP_HOST:       str = ""
    SMTP_PORT:       int = 587
    SMTP_USER:       str = ""
    SMTP_PASSWORD:   str = ""
    SMTP_FROM_EMAIL: str = ""

    # Demo Mode
    DEMO_MODE: bool = True

    @property
    def ai_provider(self) -> str:
        if self.DEEPSEEK_API_KEY:
            return "deepseek"
        if self.OPENAI_API_KEY:
            return "openai"
        if self.ANTHROPIC_API_KEY:
            return "anthropic"
        return "mock"

    @property
    def is_demo_mode(self) -> bool:
        return self.DEMO_MODE

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
