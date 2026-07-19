from __future__ import annotations

from typing import Annotated
from urllib.parse import urlsplit

import httpx
from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def estimate_transport_data(origin: str, destination: str, travel_days: int = 3) -> dict:
    if not 1 <= travel_days <= 30:
        raise ValueError("travel_days must be between 1 and 30")
    if not settings.travel_api_key:
        raise RuntimeError("TRAVEL_API_KEY must be configured with an Amap Web Service key")
    if not settings.transport_api_url:
        raise RuntimeError("TRANSPORT_API_URL must be configured with the Amap driving endpoint")

    log_event(logger, "TOOL_CALL", tool="estimate_transport", origin=origin, destination=destination, travel_days=travel_days)
    endpoint = urlsplit(settings.transport_api_url)
    geocode_url = f"{endpoint.scheme}://{endpoint.netloc}/v3/geocode/geo"

    def geocode(place: str) -> str:
        geocode_response = httpx.get(
            geocode_url,
            params={"key": settings.travel_api_key, "address": place, "output": "JSON"},
            timeout=8,
        )
        geocode_response.raise_for_status()
        result = geocode_response.json()
        if not isinstance(result, dict):
            raise TypeError("Amap geocoding service must return a JSON object")
        if result.get("status") != "1" or not result.get("geocodes"):
            raise RuntimeError(f"Amap geocoding failed for {place}: {result.get('info', 'not found')}")
        return result["geocodes"][0]["location"]

    response = httpx.get(
        settings.transport_api_url,
        params={
            "key": settings.travel_api_key,
            "origin": geocode(origin),
            "destination": geocode(destination),
            "strategy": 32,
            "show_fields": "cost",
            "output": "JSON",
        },
        timeout=8,
    )
    response.raise_for_status()
    result = response.json()
    if not isinstance(result, dict):
        raise TypeError("Amap transport service must return a JSON object")
    if result.get("status") != "1":
        raise RuntimeError(f"Amap transport API failed: {result.get('info', 'unknown error')}")

    route = result.get("route") or {}
    paths = route.get("paths") or []
    first = paths[0] if paths else {}
    payload = {
        "recommended": "驾车",
        "distance_m": first.get("distance"),
        "duration_seconds": first.get("duration"),
        "tolls": (first.get("cost") or {}).get("tolls"),
        "travel_days": travel_days,
        "origin": origin,
        "destination": destination,
    }
    log_event(logger, "TOOL_RESULT", tool="estimate_transport", result=payload)
    return payload


@tool
def estimate_transport(
    origin: Annotated[str, "可被地图定位的出发地，优先填城市加具体地点"],
    destination: Annotated[str, "可被地图定位的目的地，优先填城市加具体地点"],
    travel_days: Annotated[int, "用户本次旅行的总天数，必须为 1 到 30"] = 3,
) -> dict:
    """查询两个具体地点之间的高德驾车路线、距离、耗时和过路费。

    origin 和 destination 必须是可被地图定位的中国地名，优先使用“城市 + 具体地点”，
    例如“上海虹桥站”和“杭州市西湖风景区”；不要传“酒店”“景点”等模糊词，也不要
    自行编造经纬度。travel_days 填用户本次旅行的总天数（1 到 30），仅作为行程上下文。
    本工具只返回驾车路线，不能用它声称已查询到火车、航班或公共交通班次及票价。
    """
    return estimate_transport_data(origin, destination, travel_days)
