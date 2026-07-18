from __future__ import annotations

from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def estimate_transport_data(origin: str, destination: str, travel_days: int = 3) -> dict:
    log_event(logger, "TOOL_CALL", tool="estimate_transport", origin=origin, destination=destination, travel_days=travel_days, mode="mock" if settings.mock_mode else "remote")
    if not settings.mock_mode and settings.transport_api_url:
        try:
            import httpx

            response = httpx.get(
                settings.transport_api_url,
                params={"origin": origin, "destination": destination, "travel_days": travel_days},
                headers={"Authorization": f"Bearer {settings.travel_api_key}"} if settings.travel_api_key else {},
                timeout=8,
            )
            response.raise_for_status()
            remote = response.json()
            if isinstance(remote, dict):
                log_event(logger, "TOOL_RESULT", tool="estimate_transport", source="remote", result=remote)
                return remote
        except Exception as error:
            log_event(logger, "TOOL_REMOTE_FALLBACK", tool="estimate_transport", error=error)
    base = 420 if origin and origin != destination else 120
    result = {
        "origin": origin or "未提供出发地",
        "destination": destination,
        "recommended": "高铁 + 地铁/步行" if origin and origin != destination else "地铁 + 步行",
        "estimated_cost": base,
        "note": "实际价格会随出行日期和购票时间变化，请以官方平台为准。",
        "travel_days": travel_days,
    }
    log_event(logger, "TOOL_RESULT", tool="estimate_transport", source="local", result=result)
    return result


@tool
def estimate_transport(origin: str, destination: str, travel_days: int = 3) -> dict:
    """估算出发地到目的地以及当地移动的交通方式和费用。"""
    return estimate_transport_data(origin, destination, travel_days)
