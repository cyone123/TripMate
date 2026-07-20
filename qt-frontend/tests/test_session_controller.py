from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tripmate_qt.api.errors import ClientError
from tripmate_qt.controllers.travel_session import TravelSessionController
from tripmate_qt.domain.models import HistoryMessage, Session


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
