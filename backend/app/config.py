import json
import os
import logging
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    APP_NAME: str = "CompanyAnalyzer"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite+aiosqlite:///./company_analyzer.db"

    LLM_PROVIDER: str = "openai"
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_API_BASE: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"

    CLAUDE_API_KEY: Optional[str] = None
    CLAUDE_API_BASE: str = "https://api.anthropic.com/v1"
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"

    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 1440

    CRAWL_RATE_LIMIT: float = 2.0
    CRAWL_MAX_RETRIES: int = 3
    CRAWL_RETRY_BACKOFF: float = 1.0
    CRAWL_USE_PLAYWRIGHT: bool = True
    CRAWL_HEADLESS: bool = True
    CRAWL_PAGE_TIMEOUT: int = 30000
    CRAWL_NAVIGATION_TIMEOUT: int = 60000

    PUBLIC_DATA_CREDENTIALS: dict = {}

    USE_PUBLIC_DATA_FIRST: bool = True

    SCORE_WEIGHTS: dict = {
        "business_overview": 0.15,
        "development_prospects": 0.15,
        "management_capability": 0.12,
        "org_structure": 0.08,
        "compensation_system": 0.15,
        "talent_development": 0.10,
        "company_culture": 0.10,
        "negative_sentiment": 0.08,
        "employee_treatment": 0.07,
    }


settings = Settings()

if not settings.OPENAI_API_KEY and not settings.CLAUDE_API_KEY:
    logger.warning(
        "No LLM API key configured! "
        "Run 'python setup_llm.py' for guided setup, "
        "or create .env file with OPENAI_API_KEY. "
        "Free options: Volcengine Doubao, DeepSeek, Ollama."
    )
