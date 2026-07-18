from __future__ import annotations

import json
from typing import Any

from app.core.logging import get_logger, log_event
from app.schemas.itinerary import AgentResponse


logger = get_logger(__name__)


def parse_agent_response(raw: Any) -> AgentResponse:
    """Normalize LangGraph structured output or a plain model message."""
    log_event(logger, "AGENT_PARSE_START", raw_type=type(raw).__name__, raw_keys=list(raw.keys()) if isinstance(raw, dict) else None)
    if isinstance(raw, AgentResponse):
        log_event(logger, "AGENT_PARSE_STRUCTURED", response_type=raw.type, has_plan=bool(raw.plan))
        return raw
    if isinstance(raw, dict):
        structured = raw.get("structured_response")
        if structured is not None:
            response = structured if isinstance(structured, AgentResponse) else AgentResponse.model_validate(structured)
            log_event(logger, "AGENT_PARSE_STRUCTURED", response_type=response.type, has_plan=bool(response.plan))
            return response
        if "type" in raw and "content" in raw:
            response = AgentResponse.model_validate(raw)
            log_event(logger, "AGENT_PARSE_DIRECT", response_type=response.type, has_plan=bool(response.plan))
            return response
        messages = raw.get("messages", [])
        if messages:
            last = messages[-1]
            content = last.get("content", "") if isinstance(last, dict) else getattr(last, "content", "")
            if isinstance(content, list):
                content = "".join(str(part.get("text", part)) if isinstance(part, dict) else str(part) for part in content)
            try:
                response = AgentResponse.model_validate(json.loads(str(content)))
                log_event(logger, "AGENT_PARSE_JSON", response_type=response.type, has_plan=bool(response.plan))
                return response
            except Exception:
                log_event(logger, "AGENT_PARSE_TEXT_FALLBACK", content=content)
                return AgentResponse(type="text", content=str(content))
    log_event(logger, "AGENT_PARSE_TEXT_FALLBACK", content=raw)
    return AgentResponse(type="text", content=str(raw))
