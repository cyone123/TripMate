from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None or not value.strip():
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _as_list(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(",") if item.strip()]


@dataclass(slots=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "TripMate 智能旅行规划助手")
    app_env: str = os.getenv("APP_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    mock_mode: bool = _as_bool(os.getenv("MOCK_MODE"), True)
    llm_mock_mode: bool = _as_bool(os.getenv("LLM_MOCK_MODE"), False)
    model_name: str = os.getenv("MODEL_NAME", "gpt-4o-mini")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    embedding_api_key: str = os.getenv("EMBEDDING_API_KEY", os.getenv("OPENAI_API_KEY", ""))
    embedding_base_url: str = os.getenv("EMBEDDING_BASE_URL", os.getenv("OPENAI_BASE_URL", ""))
    embedding_mock_mode: bool = _as_bool(
        os.getenv("EMBEDDING_MOCK_MODE"),
        _as_bool(os.getenv("MOCK_MODE"), True),
    )
    travel_api_key: str = os.getenv("TRAVEL_API_KEY", "")
    weather_api_url: str = os.getenv("WEATHER_API_URL", "")
    attractions_api_url: str = os.getenv("ATTRACTIONS_API_URL", "")
    transport_api_url: str = os.getenv("TRANSPORT_API_URL", "")
    cors_origins: list[str] = field(
        default_factory=lambda: _as_list(os.getenv("CORS_ORIGINS", "http://localhost:5173"))
    )
    app_db_path: Path = field(default_factory=lambda: _resolve_path(os.getenv("APP_DB_PATH", "data/tripmate.db")))
    checkpoint_db_path: Path = field(
        default_factory=lambda: _resolve_path(os.getenv("CHECKPOINT_DB_PATH", "data/checkpoints.db"))
    )
    chroma_path: Path = field(default_factory=lambda: _resolve_path(os.getenv("CHROMA_PATH", "data/chroma")))
    chroma_collection: str = os.getenv("CHROMA_COLLECTION", "travel_knowledge")
    knowledge_path: Path = field(default_factory=lambda: _resolve_path(os.getenv("KNOWLEDGE_PATH", "data/knowledge")))
    max_history_messages: int = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))
    agent_timeout_seconds: int = int(os.getenv("AGENT_TIMEOUT_SECONDS", "60"))


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else BACKEND_DIR / path


settings = Settings()


def ensure_runtime_dirs() -> None:
    settings.app_db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.checkpoint_db_path.parent.mkdir(parents=True, exist_ok=True)
    settings.chroma_path.parent.mkdir(parents=True, exist_ok=True)
    settings.knowledge_path.mkdir(parents=True, exist_ok=True)
