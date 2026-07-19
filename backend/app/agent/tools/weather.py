from __future__ import annotations

import httpx
from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def get_weather_data(destination: str, date_range: str = "未来 3 天") -> dict:
    if not settings.weather_api_url:
        raise RuntimeError("WEATHER_API_URL must be configured")
    log_event(logger, "TOOL_CALL", tool="get_weather", destination=destination, date_range=date_range)
    response = httpx.get(
        settings.weather_api_url,
        params={"key": settings.travel_api_key, "city": destination, "date_range": date_range},
        timeout=8,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise TypeError("Weather service must return a JSON object")
    result = {**payload, "destination": destination, "date_range": date_range, "source": "remote"}
    log_event(logger, "TOOL_RESULT", tool="get_weather", result=result)
    return result


@tool
def get_weather(destination: str, date_range: str = "未来 3 天") -> dict:
    """查询旅行目的地在指定日期范围内的天气和出行建议。"""
    return get_weather_data(destination, date_range)
