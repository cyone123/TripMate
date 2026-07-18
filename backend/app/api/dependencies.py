from __future__ import annotations

from fastapi import Request


def agent_service(request: Request):
    return request.app.state.agent_service


def settings_from_app(request: Request):
    return request.app.state.settings
