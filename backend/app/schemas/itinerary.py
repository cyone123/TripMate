from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ItineraryItem(BaseModel):
    time: str
    name: str
    description: str
    duration: str = "约 2 小时"
    estimated_cost: int = 0


class ItineraryDay(BaseModel):
    day: int
    title: str
    items: list[ItineraryItem] = Field(default_factory=list)
    daily_cost: int = 0


class TravelPlan(BaseModel):
    destination: str
    summary: str
    travel_days: int = Field(ge=1, le=30)
    budget_estimate: int = Field(default=0, ge=0)
    days: list[ItineraryDay] = Field(default_factory=list)
    tips: list[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    type: Literal["text", "question", "itinerary"]
    content: str
    plan: TravelPlan | None = None
    tool_calls: list[str] = Field(default_factory=list)
