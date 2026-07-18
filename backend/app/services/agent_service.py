from __future__ import annotations

import json
import uuid
from typing import Any

from app.schemas.itinerary import AgentResponse
from app.schemas.message import HistoryMessage, MessageResponse
from app.agent.output_parser import parse_agent_response
from app.services.session_service import get_session, update_session


def _config(session_id: int) -> dict[str, dict[str, str]]:
    return {"configurable": {"thread_id": str(session_id)}}


def _message_content(message: Any) -> str:
    content = getattr(message, "content", message if isinstance(message, str) else "")
    if isinstance(content, list):
        return "".join(str(part.get("text", part)) if isinstance(part, dict) else str(part) for part in content)
    return str(content)


class AgentService:
    def __init__(self, agent: Any, checkpointer: Any, max_history: int = 20):
        self.agent = agent
        self.checkpointer = checkpointer
        self.max_history = max_history

    def send_message(self, session_id: int, content: str) -> MessageResponse:
        if get_session(session_id) is None:
            raise ValueError("SESSION_NOT_FOUND")
        raw = self.agent.invoke({"messages": [{"role": "user", "content": content}]}, config=_config(session_id))
        response = self._normalize_response(raw)
        if response.plan:
            update_session(session_id, destination=response.plan.destination)
        update_session(session_id)
        return MessageResponse(
            **response.model_dump(),
            message_id=str(uuid.uuid4()),
            session_id=session_id,
        )

    def history(self, session_id: int) -> list[HistoryMessage]:
        if get_session(session_id) is None:
            raise ValueError("SESSION_NOT_FOUND")
        state = self._read_state(session_id)
        messages = state.get("messages", []) if isinstance(state, dict) else []
        latest_plan = None
        structured_response = state.get("structured_response") if isinstance(state, dict) else None
        if structured_response is not None:
            try:
                latest_plan = parse_agent_response({"structured_response": structured_response}).plan
            except Exception:
                latest_plan = None
        result: list[HistoryMessage] = []
        for index, message in enumerate(messages[-self.max_history :]):
            if isinstance(message, dict):
                message_plan = message.get("plan")
                if message_plan is None and index == len(messages[-self.max_history :]) - 1:
                    message_plan = latest_plan
                result.append(
                    HistoryMessage(
                        id=f"{session_id}-{index}",
                        role=message.get("role", "assistant"),
                        content=message.get("content", ""),
                        response_type=message.get("response_type"),
                        plan=message_plan,
                    )
                )
            else:
                role = {"human": "user", "ai": "assistant", "tool": "tool"}.get(
                    getattr(message, "type", "assistant"), "assistant"
                )
                if role == "tool":
                    continue
                result.append(HistoryMessage(id=f"{session_id}-{index}", role=role, content=_message_content(message)))
        return result

    def delete_thread(self, session_id: int) -> None:
        thread_id = str(session_id)
        target = getattr(self.agent, "checkpointer", self.checkpointer)
        if hasattr(target, "delete_thread"):
            target.delete_thread(thread_id)
        elif hasattr(target, "delete_for_thread"):
            target.delete_for_thread(thread_id)

    def _read_state(self, session_id: int) -> dict[str, Any]:
        config = _config(session_id)
        if hasattr(self.agent, "get_state"):
            state = self.agent.get_state(config)
            if isinstance(state, dict):
                return state
            values = getattr(state, "values", None)
            if isinstance(values, dict):
                return values
        if hasattr(self.checkpointer, "load"):
            return self.checkpointer.load(str(session_id))
        return {}

    def _normalize_response(self, raw: Any) -> AgentResponse:
        return parse_agent_response(raw)
