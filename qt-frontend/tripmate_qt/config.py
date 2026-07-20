"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_base_url: str = "http://localhost:8000/api"
    request_timeout_ms: int = 90_000
    theme: str = "system"


def load_settings() -> Settings:
    """Load local .env first, while allowing environment variables to win."""
    root = Path(__file__).resolve().parents[1]
    load_dotenv(root / ".env", override=False)
    base_url = os.getenv("TRIPMATE_API_BASE_URL", Settings.api_base_url).rstrip("/")
    raw_timeout = os.getenv("TRIPMATE_REQUEST_TIMEOUT_MS", str(Settings.request_timeout_ms))
    try:
        timeout = max(1_000, int(raw_timeout))
    except ValueError:
        timeout = Settings.request_timeout_ms
    theme = os.getenv("TRIPMATE_THEME", Settings.theme).lower()
    return Settings(api_base_url=base_url, request_timeout_ms=timeout, theme=theme)
