from __future__ import annotations

from typing import Annotated

import httpx
from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def search_attractions_data(destination: str, category: str = "景点", duration: str = "2 小时") -> list[dict]:
    if not settings.travel_api_key:
        raise RuntimeError("TRAVEL_API_KEY must be configured with an Amap Web Service key")
    if not settings.attractions_api_url:
        raise RuntimeError("ATTRACTIONS_API_URL must be configured with the Amap place endpoint")

    log_event(logger, "TOOL_CALL", tool="search_attractions", destination=destination, category=category, duration=duration)
    response = httpx.get(
        settings.attractions_api_url,
        params={
            "key": settings.travel_api_key,
            "types": category,
            "region": destination,
            "city_limit": "true",
            "page_size": 10,
            "output": "JSON",
        },
        timeout=8,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise TypeError("Amap attractions service must return a JSON object")
    if payload.get("status") != "1":
        raise RuntimeError(f"Amap attractions API failed: {payload.get('info', 'unknown error')}")

    result = [
        {
            "name": item.get("name"),
            "address": item.get("address"),
            "type": item.get("type"),
            "location": item.get("location"),
            "tel": item.get("tel"),
            "requested_duration": duration,
        }
        for item in payload.get("pois", [])
    ]
    log_event(logger, "TOOL_RESULT", tool="search_attractions", result_count=len(result))
    return result


@tool
def search_attractions(
    destination: Annotated[str, "要搜索景点等的中国城市或区县名称"],
    category: Annotated[str, "地图搜索关键词，如博物馆、亲子乐园；无偏好时填景点"] = "景点",
    duration: Annotated[str, "计划留给景点的时间，如 2 小时、半天或全天"] = "半天",
) -> list[dict]:
    """按目的地和用户偏好搜索景点或活动场所。

    当目的地已经明确，需要为行程挑选真实 POI 时调用。destination 填中国城市或
    区县名称，例如“杭州市”，不要填出发地。category 填能直接用于地图搜索的简短
    关键词，例如“博物馆”“亲子乐园”“自然风光”,“餐厅”“酒店”等，
    不要把多个无关偏好写成长句。duration 填计划留给景点的时长，如“2 小时”“半天”
    或“全天”；它用于行程筛选上下文，不代表高德返回了官方建议游玩时长。
    """
    return search_attractions_data(destination, category, duration)
