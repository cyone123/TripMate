from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tripmate_qt.api.errors import ClientError
from tripmate_qt.controllers.travel_session import TravelSessionController
from tripmate_qt.domain.models import HistoryMessage, MessageResponse, Session


@dataclass
class Pending:
    success: Any
    failure: Any


class FakeApi:
    def __init__(self):
        self.pending: list[Pending] = []

    def _queue(self, success, failure):
        self.pending.append(Pending(success, failure))

    def health(self, success, failure): self._queue(success, failure)
    def list_sessions(self, success, failure): self._queue(success, failure)
    def create_session(self, title, success, failure): self._queue(success, failure)
    def delete_session(self, session_id, success, failure): self._queue(success, failure)
    def list_messages(self, session_id, success, failure): self._queue(success, failure)
    def send_message(self, session_id, content, success, failure): self._queue(success, failure)
    def succeed(self, index, value): self.pending[index].success(value)
    def fail(self, index, error): self.pending[index].failure(error)


class StreamingFakeApi(FakeApi):
    def send_message_stream(self, session_id, content, event, success, failure):
        self.stream_event = event
        self._queue(success, failure)


def session(session_id: int) -> Session:
    return Session(session_id, f"行程 {session_id}", None, "2026-01-01", "2026-01-01")


def test_late_history_cannot_replace_new_selection(qapp):
    api = FakeApi()
    controller = TravelSessionController(api)
    controller.sessions = [session(1), session(2)]

    controller.select_session(1)
    controller.select_session(2)
    api.succeed(0, [HistoryMessage("old", "assistant", "旧会话")])
    api.succeed(1, [HistoryMessage("new", "assistant", "新会话")])

    assert controller.active_session_id == 2
    assert [message.content for message in controller.messages] == ["新会话"]


def test_bootstrap_creates_default_session_when_empty(qapp):
    api = FakeApi()
    controller = TravelSessionController(api)

    controller.initialize()
    api.succeed(0, {"status": "ok"})
    api.succeed(1, [])
    api.succeed(2, session(3))
    api.succeed(3, [])

    assert controller.connection_state == "online"
    assert controller.active_session_id == 3
    assert controller.sessions[0].id == 3


def test_failed_send_resyncs_history(qapp):
    api = FakeApi()
    controller = TravelSessionController(api)
    controller.sessions = [session(1)]
    controller.active_session_id = 1

    controller.send_message("上海两日游")
    api.fail(0, ClientError("http", "Agent 暂不可用", 502, "AGENT_ERROR"))
    api.succeed(1, [HistoryMessage("saved", "user", "上海两日游")])

    assert controller.sending is False
    assert [message.id for message in controller.messages] == ["saved"]
    assert controller.error and "Agent 暂不可用" in controller.error.message


def test_stream_activity_is_rendered_and_cleared_after_response(qapp):
    api = StreamingFakeApi()
    controller = TravelSessionController(api)
    controller.sessions = [session(1)]
    controller.active_session_id = 1

    controller.send_message("杭州天气")
    api.stream_event({"type": "status", "kind": "tool_start", "label": "正在查询天气信息"})
    assert controller.agent_activity == "正在查询天气信息"
    api.succeed(0, MessageResponse("text", "杭州天气不错。", None, (), "assistant-1", 1))

    assert controller.sending is False
    assert controller.agent_activity == ""
    assert controller.messages[-1].content == "杭州天气不错。"


def test_duplicate_response_id_is_only_rendered_once(qapp):
    api = FakeApi()
    controller = TravelSessionController(api)
    controller.sessions = [session(1)]
    controller.active_session_id = 1
    response = MessageResponse("text", "杭州天气不错。", None, (), "assistant-1", 1)

    controller._on_sent(1, response)
    controller._on_sent(1, response)

    assert [message.id for message in controller.messages] == ["assistant-1"]
