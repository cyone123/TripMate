"""Stable errors exposed to the controller and user interface."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClientError(Exception):
    kind: str
    message: str
    status_code: int | None = None
    server_code: str | None = None

    def __str__(self) -> str:
        return self.message
