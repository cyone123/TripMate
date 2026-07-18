from __future__ import annotations

from typing import Any, TypedDict


class TravelState(TypedDict, total=False):
    messages: list[Any]
    travel_profile: dict[str, Any]
    current_plan: dict[str, Any] | None
    response_type: str
