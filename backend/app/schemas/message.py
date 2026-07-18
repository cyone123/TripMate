from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.itinerary import AgentResponse, TravelPlan


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class MessageResponse(AgentResponse):
    message_id: str
    session_id: int


class HistoryMessage(BaseModel):
    id: str
    role: str
    content: str
    response_type: str | None = None
    plan: TravelPlan | None = None
