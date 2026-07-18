from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SessionCreate(BaseModel):
    title: str = Field(default="新的旅行计划", min_length=1, max_length=80)


class SessionResponse(BaseModel):
    id: int
    title: str
    destination: str | None = None
    created_at: datetime
    updated_at: datetime


class SessionDetail(SessionResponse):
    message_count: int = 0
