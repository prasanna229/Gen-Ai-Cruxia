"""
AetherFlow — Centralized Configuration
Loads all environment variables and provides typed settings via Pydantic.
"""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # ── Application ──────────────────────────────────────────
    APP_NAME: str = "Cruxia Workspace"
    APP_VERSION: str = "2.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    APP_TAGLINE: str = "A workspace for tasks, scheduling, notes, and focused work sessions."

    # ── Database ─────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/aetherflow"

    # ── OpenRouter AI / Qwen ──────────────────────────────────
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "qwen/qwen3.6-plus:free"

    # ── Vertex AI / Google Cloud ──────────────────────────────
    USE_VERTEX_AI: bool = True
    VERTEX_PROJECT_ID: str = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    VERTEX_LOCATION: str = "us-central1"
    VERTEX_MODEL: str = "gemini-1.5-pro-002"

    # ── Agent Config ─────────────────────────────────────────
    ORCHESTRATOR_TEMPERATURE: float = 0.2
    AGENT_TEMPERATURE: float = 0.3
    MAX_AGENT_RETRIES: int = 3
    AGENT_TIMEOUT_SECONDS: int = 30

    # ── CORS ─────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = ["*"]

    # ── Pomodoro / Voice ─────────────────────────────────────
    POMODORO_MAX_CHECKLIST_ITEMS: int = 5
    POMODORO_DEFAULT_MINUTES: int = 25
    TTS_LANGUAGE_CODE: str = "en-US"
    TTS_VOICE_NAME: str = "en-US-Neural2-D"
    TTS_SPEAKING_RATE: float = 1.0

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Cached singleton for app settings."""
    return Settings()
