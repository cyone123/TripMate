from __future__ import annotations

import json
from typing import Any

from app.schemas.itinerary import AgentResponse


def parse_agent_response(raw: Any) -> AgentResponse:
    """Normalize LangGraph structured output or a plain model message."""
    if isinstance(raw, AgentResponse):
        return raw
    if isinstance(raw, dict):
        structured = raw.get("structured_response")
        if structured is not None:
            return structured if isinstance(structured, AgentResponse) else AgentResponse.model_validate(structured)
        if "type" in raw and "content" in raw:
            return AgentResponse.model_validate(raw)
        messages = raw.get("messages", [])
        if messages:
            last = messages[-1]
            content = last.get("content", "") if isinstance(last, dict) else getattr(last, "content", "")
            if isinstance(content, list):
                content = "".join(str(part.get("text", part)) if isinstance(part, dict) else str(part) for part in content)
            try:
                return AgentResponse.model_validate(json.loads(str(content)))
            except Exception:
                return AgentResponse(type="text", content=str(content))
    return AgentResponse(type="text", content=str(raw))
