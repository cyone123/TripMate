from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from app.core.logging import get_logger, log_event
from app.schemas.itinerary import AgentResponse
from app.schemas.message import HistoryMessage, MessageResponse
from app.agent.output_parser import parse_agent_response
from app.services import message_store
from app.services.session_service import get_session, update_session


logger = get_logger(__name__)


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

    async def send_message(self, session_id: int, content: str) -> MessageResponse:
        if get_session(session_id) is None:
            raise ValueError("SESSION_NOT_FOUND")
        started = time.perf_counter()
        log_event(logger, "AGENT_INPUT", session_id=session_id, thread_id=session_id, content=content)
        await self._ensure_projection(session_id)
        user_message_id = str(uuid.uuid4())
        message_store.save_message(
            session_id,
            role="user",
            content=content,
            message_id=user_message_id,
        )
        try:
            raw = await self.agent.ainvoke(
                {"messages": [{"role": "user", "content": content}]},
                config=_config(session_id),
            )
            log_event(
                logger,
                "AGENT_RAW_OUTPUT",
                session_id=session_id,
                raw_type=type(raw).__name__,
                raw_keys=list(raw.keys()) if isinstance(raw, dict) else None,
            )
            response = self._normalize_response(raw)
        except Exception as error:
            log_event(logger, "AGENT_ERROR", session_id=session_id, error=error)
            raise
        return self._persist_response(session_id, response, started)

    async def stream_message(self, session_id: int, content: str) -> AsyncIterator[dict[str, Any]]:
        """Stream tool lifecycle events, then persist and emit the final response.

        LangGraph's v2 event schema is used deliberately here: ``on_tool_start``
        and ``on_tool_end`` are stable lifecycle events and do not expose provider-
        specific message chunk shapes to either frontend.
        """
        if get_session(session_id) is None:
            raise ValueError("SESSION_NOT_FOUND")
        started = time.perf_counter()
        await self._ensure_projection(session_id)
        user_message_id = str(uuid.uuid4())
        message_store.save_message(session_id, role="user", content=content, message_id=user_message_id)
        yield {"type": "status", "kind": "thinking", "label": "正在分析你的旅行需求"}

        candidate: Any = None
        try:
            if hasattr(self.agent, "astream_events"):
                async for event in self.agent.astream_events(
                    {"messages": [{"role": "user", "content": content}]},
                    config=_config(session_id),
                    version="v2",
                ):
                    event_name = event.get("event") if isinstance(event, dict) else None
                    if event_name == "on_tool_start":
                        tool = str(event.get("name") or "tool")
                        yield {
                            "type": "status",
                            "kind": "tool_start",
                            "tool": tool,
                            "label": self._tool_label(tool, running=True),
                        }
                    elif event_name == "on_tool_end":
                        tool = str(event.get("name") or "tool")
                        yield {
                            "type": "status",
                            "kind": "tool_end",
                            "tool": tool,
                            "label": self._tool_label(tool, running=False),
                        }
                    elif event_name == "on_chain_end":
                        data = event.get("data", {}) if isinstance(event, dict) else {}
                        output = data.get("output") if isinstance(data, dict) else None
                        if isinstance(output, AgentResponse) or (
                            isinstance(output, dict)
                            and ("structured_response" in output or "messages" in output or {"type", "content"}.issubset(output))
                        ):
                            candidate = output
            else:
                # Test doubles and older graph wrappers may only implement ainvoke.
                candidate = await self.agent.ainvoke(
                    {"messages": [{"role": "user", "content": content}]},
                    config=_config(session_id),
                )

            state = await self._read_state(session_id)
            if isinstance(state, dict) and state.get("structured_response") is not None:
                candidate = state
            elif candidate is None:
                candidate = state
            response = self._normalize_response(candidate)
            result = self._persist_response(session_id, response, started)
            yield {"type": "message", "message": result.model_dump()}
        except Exception as error:
            log_event(logger, "AGENT_ERROR", session_id=session_id, error=error)
            yield {"type": "error", "message": f"Agent 暂时无法完成请求：{error}"}

    def _persist_response(self, session_id: int, response: AgentResponse, started: float) -> MessageResponse:
        response_message_id = str(uuid.uuid4())
        message_store.save_message(
            session_id,
            role="assistant",
            content=response.content,
            response_type=response.type,
            plan=response.plan,
            message_id=response_message_id,
        )
        if response.plan:
            update_session(session_id, destination=response.plan.destination)
        update_session(session_id)
        log_event(
            logger,
            "AGENT_OUTPUT",
            session_id=session_id,
            response_type=response.type,
            has_plan=bool(response.plan),
            tool_calls=response.tool_calls,
            elapsed_ms=round((time.perf_counter() - started) * 1000, 1),
            content=response.content,
        )
        return MessageResponse(**response.model_dump(), message_id=response_message_id, session_id=session_id)

    @staticmethod
    def _tool_label(tool: str, *, running: bool) -> str:
        labels = {
            "get_weather": "天气信息",
            "search_attractions": "景点信息",
            "estimate_transport": "交通路线",
            "retrieve_travel_knowledge": "旅行知识",
        }
        subject = labels.get(tool, tool)
        return f"正在查询{subject}" if running else f"已完成{subject}查询"

    async def history(self, session_id: int) -> list[HistoryMessage]:
        if get_session(session_id) is None:
            raise ValueError("SESSION_NOT_FOUND")
        await self._ensure_projection(session_id)
        messages = message_store.list_messages(session_id, self.max_history)
        log_event(logger, "HISTORY_READ", session_id=session_id, message_count=len(messages))
        return messages

    async def _ensure_projection(self, session_id: int) -> None:
        if message_store.has_messages(session_id):
            return
        log_event(logger, "HISTORY_BACKFILL_START", session_id=session_id)
        legacy = await self._reconstruct_legacy_history(session_id)
        for item in legacy:
            message_store.save_message(
                session_id,
                role=item.role,
                content=item.content,
                response_type=item.response_type,
                plan=item.plan,
                message_id=item.id,
            )
        log_event(logger, "HISTORY_BACKFILL_DONE", session_id=session_id, message_count=len(legacy))

    async def _reconstruct_legacy_history(self, session_id: int) -> list[HistoryMessage]:
        """Backfill UI history from old LangGraph checkpoints created before session_messages."""
        if hasattr(self.checkpointer, "alist"):
            checkpoints = [
                checkpoint
                async for checkpoint in self.checkpointer.alist(
                    _config(session_id), limit=1000
                )
            ]
            log_event(logger, "CHECKPOINT_HISTORY_SCAN", session_id=session_id, checkpoint_count=len(checkpoints))
            checkpoints.reverse()
            return self._project_checkpoints(session_id, checkpoints)
        if hasattr(self.checkpointer, "list"):
            checkpoints = list(
                self.checkpointer.list(_config(session_id), limit=1000)
            )
            log_event(logger, "CHECKPOINT_HISTORY_SCAN", session_id=session_id, checkpoint_count=len(checkpoints))
            checkpoints.reverse()
            return self._project_checkpoints(session_id, checkpoints)

        state = await self._read_state(session_id)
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

    async def delete_thread(self, session_id: int) -> None:
        thread_id = str(session_id)
        target = getattr(self.agent, "checkpointer", self.checkpointer)
        if hasattr(target, "adelete_thread"):
            await target.adelete_thread(thread_id)
        elif hasattr(target, "delete_thread"):
            target.delete_thread(thread_id)
        elif hasattr(target, "delete_for_thread"):
            target.delete_for_thread(thread_id)
        log_event(logger, "AGENT_THREAD_DELETE", session_id=session_id, thread_id=thread_id)

    async def _read_state(self, session_id: int) -> dict[str, Any]:
        config = _config(session_id)
        if hasattr(self.agent, "aget_state"):
            state = await self.agent.aget_state(config)
            if isinstance(state, dict):
                return state
            values = getattr(state, "values", None)
            if isinstance(values, dict):
                return values
        elif hasattr(self.agent, "get_state"):
            state = self.agent.get_state(config)
            if isinstance(state, dict):
                return state
            values = getattr(state, "values", None)
            if isinstance(values, dict):
                return values
        if hasattr(self.checkpointer, "load"):
            return self.checkpointer.load(str(session_id))
        return {}

    def _project_checkpoints(self, session_id: int, checkpoints: list[Any]) -> list[HistoryMessage]:
        result: list[HistoryMessage] = []
        seen_messages: set[tuple] = set()
        seen_structured: set[str] = set()
        for checkpoint in checkpoints:
            values = checkpoint.checkpoint.get("channel_values", {})
            for message in values.get("messages", []):
                role = {"human": "user", "ai": "assistant"}.get(
                    getattr(message, "type", ""), ""
                )
                if role not in {"user", "assistant"}:
                    continue
                content = _message_content(message)
                signature = (role, getattr(message, "id", None), content)
                if signature in seen_messages:
                    continue
                seen_messages.add(signature)
                if content.strip():
                    result.append(
                        HistoryMessage(
                            id=f"legacy-{session_id}-{len(result)}",
                            role=role,
                            content=content,
                        )
                    )

            structured = values.get("structured_response")
            if structured is not None:
                try:
                    response = parse_agent_response({"structured_response": structured})
                except Exception:
                    continue
                fingerprint = json.dumps(
                    response.model_dump(), ensure_ascii=False, sort_keys=True
                )
                if fingerprint in seen_structured:
                    continue
                seen_structured.add(fingerprint)
                result.append(
                    HistoryMessage(
                        id=f"legacy-{session_id}-{len(result)}",
                        role="assistant",
                        content=response.content,
                        response_type=response.type,
                        plan=response.plan,
                    )
                )
        log_event(
            logger,
            "CHECKPOINT_HISTORY_RECONSTRUCTED",
            session_id=session_id,
            message_count=len(result),
        )
        return result

    def _normalize_response(self, raw: Any) -> AgentResponse:
        return parse_agent_response(raw)
