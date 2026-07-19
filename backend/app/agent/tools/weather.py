from __future__ import annotations

from typing import Annotated

import httpx
from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def get_weather_data(destination: str, date_range: str = "未来 3 天") -> dict:
    if not settings.travel_api_key:
        raise RuntimeError("TRAVEL_API_KEY must be configured with an Amap Web Service key")
    if not settings.weather_api_url:
        raise RuntimeError("WEATHER_API_URL must be configured with the Amap weather endpoint")

    log_event(logger, "TOOL_CALL", tool="get_weather", destination=destination, date_range=date_range)
    response = httpx.get(
        settings.weather_api_url,
        params={
            "key": settings.travel_api_key,
            "city": destination,
            "extensions": "all",
            "output": "JSON",
        },
        timeout=8,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise TypeError("Amap weather service must return a JSON object")
    if payload.get("status") != "1":
        raise RuntimeError(f"Amap weather API failed: {payload.get('info', 'unknown error')}")

    forecasts = payload.get("forecasts") or []
    result = {
        "destination": destination,
        "date_range": date_range,
        "city": forecasts[0].get("city") if forecasts else destination,
        "adcode": forecasts[0].get("adcode") if forecasts else None,
        "forecasts": forecasts[0].get("casts", []) if forecasts else [],
        "source": "amap",
    }
    log_event(logger, "TOOL_RESULT", tool="get_weather", result=result)
    return result


@tool
def get_weather(
    destination: Annotated[str, "中国城市/区县名称或高德 adcode，不要传景点或酒店名"],
    date_range: Annotated[str, "用户的旅行日期范围；未提供时填“未来 3 天”"] = "未来 3 天",
) -> dict:
    """查询目的地未来几天的天气预报。

    destination 必须是中国城市/区县名称或高德 adcode，例如“杭州市”或“330100”；
    不要传景点名、酒店名或完整地址。date_range 填用户提到的旅行日期范围，
    例如“2026-07-20 至 2026-07-22”；未提供日期时使用“未来 3 天”。
    高德仅返回近期预报，超出返回范围时应向用户说明，不能编造天气。
    """
    return get_weather_data(destination, date_range)
