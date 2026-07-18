from __future__ import annotations

import json
import logging
import os
from typing import Any


def compact(value: Any, max_chars: int = 240) -> str:
    """Make log fields readable without dumping prompts, documents, or secrets."""
    if isinstance(value, str):
        text = value.replace("\n", " ").strip()
    else:
        try:
            text = json.dumps(value, ensure_ascii=False, default=str)
        except Exception:
            text = str(value)
    return text if len(text) <= max_chars else f"{text[:max_chars]}…"


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def log_event(logger: logging.Logger, event: str, **fields: Any) -> None:
    details = " ".join(f"{key}={compact(value)}" for key, value in fields.items())
    logger.info("[%s] %s", event, details)


def configure_logging() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)
