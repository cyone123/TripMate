from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class SessionRecord:
    id: int
    title: str
    destination: str | None
    created_at: str
    updated_at: str
