from __future__ import annotations

import httpx
from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def search_attractions_data(destination: str, category: str = "综合", duration: str = "半天") -> list[dict]:
    if not settings.attractions_api_url:
        raise RuntimeError("ATTRACTIONS_API_URL must be configured")
    log_event(logger, "TOOL_CALL", tool="search_attractions", destination=destination, category=category, duration=duration)
    response = httpx.get(
        settings.attractions_api_url,
        params={"destination": destination, "category": category, "duration": duration},
        headers={"Authorization": f"Bearer {settings.travel_api_key}"} if settings.travel_api_key else {},
        timeout=8,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise TypeError("Attractions service must return a JSON array")
    log_event(logger, "TOOL_RESULT", tool="search_attractions", result_count=len(payload))
    return payload


@tool
def search_attractions(destination: str, category: str = "综合", duration: str = "半天") -> list[dict]:
    """查询目的地适合用户偏好的景点和活动。"""
    return search_attractions_data(destination, category, duration)
