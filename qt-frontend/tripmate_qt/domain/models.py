"""Immutable, UI-friendly representations of the public FastAPI contract."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence


class PayloadError(ValueError):
    """Raised when a server payload cannot satisfy the public API contract."""


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise PayloadError(f"{name} 必须是对象。")
    return value


def _text(value: Any, name: str, *, default: str | None = None) -> str:
    if value is None and default is not None:
        return default
    if not isinstance(value, str):
        raise PayloadError(f"{name} 必须是文本。")
    return value


def _integer(value: Any, name: str, *, default: int | None = None) -> int:
    if value is None and default is not None:
        return default
    if isinstance(value, bool) or not isinstance(value, int):
        raise PayloadError(f"{name} 必须是整数。")
    return value


def _list(value: Any, name: str) -> Sequence[Any]:
    if not isinstance(value, list):
        raise PayloadError(f"{name} 必须是列表。")
    return value


@dataclass(frozen=True)
class Session:
    id: int
    title: str
    destination: str | None
    created_at: str
    updated_at: str

    @classmethod
    def from_json(cls, payload: Any) -> "Session":
        data = _mapping(payload, "会话")
        destination = data.get("destination")
        if destination is not None and not isinstance(destination, str):
            raise PayloadError("destination 必须是文本或空值。")
        return cls(
            id=_integer(data.get("id"), "id"),
            title=_text(data.get("title"), "title"),
            destination=destination,
            created_at=_text(data.get("created_at"), "created_at"),
            updated_at=_text(data.get("updated_at"), "updated_at"),
        )


@dataclass(frozen=True)
class ItineraryItem:
    time: str
    name: str
    description: str
    duration: str = "约 2 小时"
    estimated_cost: int = 0

    @classmethod
    def from_json(cls, payload: Any) -> "ItineraryItem":
        data = _mapping(payload, "行程项目")
        return cls(
            time=_text(data.get("time"), "time"),
            name=_text(data.get("name"), "name"),
            description=_text(data.get("description"), "description"),
            duration=_text(data.get("duration"), "duration", default="约 2 小时"),
            estimated_cost=max(0, _integer(data.get("estimated_cost"), "estimated_cost", default=0)),
        )


@dataclass(frozen=True)
class ItineraryDay:
    day: int
    title: str
    items: tuple[ItineraryItem, ...] = field(default_factory=tuple)
    daily_cost: int = 0

    @classmethod
    def from_json(cls, payload: Any) -> "ItineraryDay":
        data = _mapping(payload, "行程天")
        return cls(
            day=_integer(data.get("day"), "day"),
            title=_text(data.get("title"), "title"),
            items=tuple(ItineraryItem.from_json(item) for item in _list(data.get("items", []), "items")),
            daily_cost=max(0, _integer(data.get("daily_cost"), "daily_cost", default=0)),
        )


@dataclass(frozen=True)
class TravelPlan:
    destination: str
    summary: str
    travel_days: int
    budget_estimate: int = 0
    days: tuple[ItineraryDay, ...] = field(default_factory=tuple)
    tips: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def from_json(cls, payload: Any) -> "TravelPlan":
        data = _mapping(payload, "旅行计划")
        tips = tuple(_text(tip, "tips 项") for tip in _list(data.get("tips", []), "tips"))
        return cls(
            destination=_text(data.get("destination"), "destination"),
            summary=_text(data.get("summary"), "summary"),
            travel_days=_integer(data.get("travel_days"), "travel_days"),
            budget_estimate=max(0, _integer(data.get("budget_estimate"), "budget_estimate", default=0)),
            days=tuple(ItineraryDay.from_json(day) for day in _list(data.get("days", []), "days")),
            tips=tips,
        )


@dataclass(frozen=True)
class HistoryMessage:
    id: str
    role: str
    content: str
    response_type: str | None = None
    plan: TravelPlan | None = None

    @classmethod
    def from_json(cls, payload: Any) -> "HistoryMessage":
        data = _mapping(payload, "历史消息")
        response_type = data.get("response_type")
        if response_type is not None and response_type not in {"text", "question", "itinerary"}:
            raise PayloadError("response_type 无效。")
        plan = data.get("plan")
        return cls(
            id=_text(data.get("id"), "id"),
            role=_text(data.get("role"), "role"),
            content=_text(data.get("content"), "content"),
            response_type=response_type,
            plan=TravelPlan.from_json(plan) if plan is not None else None,
        )


@dataclass(frozen=True)
class MessageResponse:
    type: str
    content: str
    plan: TravelPlan | None
    tool_calls: tuple[str, ...]
    message_id: str
    session_id: int

    @classmethod
    def from_json(cls, payload: Any) -> "MessageResponse":
        data = _mapping(payload, "消息响应")
        response_type = _text(data.get("type"), "type")
        if response_type not in {"text", "question", "itinerary"}:
            raise PayloadError("type 无效。")
        return cls(
            type=response_type,
            content=_text(data.get("content"), "content"),
            plan=TravelPlan.from_json(data["plan"]) if data.get("plan") is not None else None,
            tool_calls=tuple(_text(call, "tool_calls 项") for call in _list(data.get("tool_calls", []), "tool_calls")),
            message_id=_text(data.get("message_id"), "message_id"),
            session_id=_integer(data.get("session_id"), "session_id"),
        )
