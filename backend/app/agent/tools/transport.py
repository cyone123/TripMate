from __future__ import annotations

import httpx
from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def estimate_transport_data(origin: str, destination: str, travel_days: int = 3) -> dict:
    if not settings.transport_api_url:
        raise RuntimeError("TRANSPORT_API_URL must be configured")
    log_event(logger, "TOOL_CALL", tool="estimate_transport", origin=origin, destination=destination, travel_days=travel_days)
    response = httpx.get(
        settings.transport_api_url,
        params={"origin": origin, "destination": destination, "travel_days": travel_days},
        headers={"Authorization": f"Bearer {settings.travel_api_key}"} if settings.travel_api_key else {},
        timeout=8,
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise TypeError("Transport service must return a JSON object")
    log_event(logger, "TOOL_RESULT", tool="estimate_transport", result=payload)
    return payload


@tool
def estimate_transport(origin: str, destination: str, travel_days: int = 3) -> dict:
    """估算出发地到目的地以及当地移动的交通方式和费用。"""
    return estimate_transport_data(origin, destination, travel_days)
