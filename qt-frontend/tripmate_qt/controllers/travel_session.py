"""State machine coordinating session, history, and agent requests."""

from __future__ import annotations

from typing import Any

from PyQt5.QtCore import QObject, pyqtSignal

from tripmate_qt.api.errors import ClientError
from tripmate_qt.domain.models import HistoryMessage, MessageResponse, Session, TravelPlan


class TravelSessionController(QObject):
    """The sole owner of workspace state; views only render and invoke commands."""

    state_changed = pyqtSignal()
    connection_changed = pyqtSignal(str)
    sessions_changed = pyqtSignal()
    messages_changed = pyqtSignal()
    plan_changed = pyqtSignal()
    error_changed = pyqtSignal(object)
    busy_changed = pyqtSignal()
    activity_changed = pyqtSignal(str)

    def __init__(self, api: Any, parent: QObject | None = None):
        super().__init__(parent)
        self.api = api
        self.connection_state = "checking"
        self.sessions: list[Session] = []
        self.active_session_id: int | None = None
        self.messages: list[HistoryMessage] = []
        self.current_plan: TravelPlan | None = None
        self.booting = False
        self.sending = False
        self.agent_activity = ""
        self.session_operation_pending = False
        self.error: ClientError | None = None
        self._selection_generation = 0

    @property
    def active_session(self) -> Session | None:
        return next((session for session in self.sessions if session.id == self.active_session_id), None)

    @property
    def is_busy(self) -> bool:
        return self.booting or self.sending or self.session_operation_pending

    def initialize(self) -> None:
        if self.booting:
            return
        self.booting = True
        self._set_connection("checking")
        self._set_error(None)
        self._emit_busy()
        self.api.health(self._on_health, self._on_health_error)

    def retry(self) -> None:
        self.initialize()

    def refresh_sessions(self, after: callable | None = None) -> None:
        self.api.list_sessions(lambda sessions: self._on_sessions(sessions, after), self._on_error)

    def select_session(self, session_id: int) -> None:
        if self.is_busy or session_id == self.active_session_id:
            return
        self._set_error(None)
        self.active_session_id = session_id
        self.messages = []
        self.current_plan = None
        self._set_activity("")
        self._selection_generation += 1
        generation = self._selection_generation
        self.sessions_changed.emit()
        self.messages_changed.emit()
        self.plan_changed.emit()
        self.state_changed.emit()
        self.api.list_messages(
            session_id,
            lambda messages: self._on_history(session_id, generation, messages),
            lambda error: self._on_history_error(session_id, generation, error),
        )

    def create_new_session(self) -> None:
        if self.is_busy:
            return
        self._set_error(None)
        self.session_operation_pending = True
        self._emit_busy()
        self.api.create_session("新的旅行计划", self._on_created, self._on_error)

    def remove_session(self, session_id: int) -> None:
        if self.is_busy:
            return
        self._set_error(None)
        self.session_operation_pending = True
        self._emit_busy()
        self.api.delete_session(
            session_id,
            lambda _: self._on_deleted(session_id),
            lambda error: self._on_delete_error(session_id, error),
        )

    def send_message(self, content: str) -> None:
        text = content.strip()
        if self.is_busy or self.active_session_id is None or not text:
            return
        if len(text) > 4000:
            self._set_error(ClientError("invalid_payload", "单条消息不能超过 4000 个字符。"))
            return
        session_id = self.active_session_id
        optimistic = HistoryMessage(f"local-{id(self)}-{len(self.messages)}", "user", text)
        self.messages.append(optimistic)
        self.sending = True
        self._set_activity("正在分析你的旅行需求")
        self._set_error(None)
        self.messages_changed.emit()
        self._emit_busy()
        stream = getattr(self.api, "send_message_stream", None)
        if callable(stream):
            stream(
                session_id,
                text,
                lambda event: self._on_stream_event(session_id, event),
                lambda response: self._on_sent(session_id, response),
                lambda error: self._on_send_error(session_id, error),
            )
        else:
            self.api.send_message(
                session_id,
                text,
                lambda response: self._on_sent(session_id, response),
                lambda error: self._on_send_error(session_id, error),
            )

    def shutdown(self) -> None:
        cancel = getattr(self.api, "cancel_all", None)
        if callable(cancel):
            cancel()

    def _on_health(self, _: object) -> None:
        self._set_connection("online")
        self.refresh_sessions(self._finish_bootstrap)

    def _on_health_error(self, error: ClientError) -> None:
        self.booting = False
        self._set_connection("offline")
        self._set_error(error)
        self._emit_busy()

    def _on_sessions(self, sessions: list[Session], after: callable | None = None) -> None:
        self.sessions = sessions
        self.sessions_changed.emit()
        self.state_changed.emit()
        if after:
            after()

    def _finish_bootstrap(self) -> None:
        if self.sessions:
            self.booting = False
            self._emit_busy()
            self.select_session(self.sessions[0].id)
        else:
            self.booting = False
            self._emit_busy()
            self.create_new_session()

    def _on_created(self, session: Session) -> None:
        self.session_operation_pending = False
        self.sessions = [session, *(item for item in self.sessions if item.id != session.id)]
        self.sessions_changed.emit()
        self._emit_busy()
        self.select_session(session.id)

    def _on_deleted(self, session_id: int) -> None:
        self.session_operation_pending = False
        was_active = session_id == self.active_session_id
        self.sessions = [item for item in self.sessions if item.id != session_id]
        self.sessions_changed.emit()
        if was_active:
            self.active_session_id = None
            self.messages = []
            self.current_plan = None
            self._selection_generation += 1
            self.messages_changed.emit()
            self.plan_changed.emit()
        self._emit_busy()
        if was_active:
            if self.sessions:
                self.select_session(self.sessions[0].id)
            else:
                self.create_new_session()
        else:
            self.refresh_sessions()

    def _on_delete_error(self, session_id: int, error: ClientError) -> None:
        if error.status_code == 404:
            self._on_deleted(session_id)
            return
        self._on_error(error)

    def _on_history(self, session_id: int, generation: int, messages: list[HistoryMessage]) -> None:
        if session_id != self.active_session_id or generation != self._selection_generation:
            return
        self.messages = messages
        self.current_plan = next((message.plan for message in reversed(messages) if message.plan), None)
        self.messages_changed.emit()
        self.plan_changed.emit()
        self.state_changed.emit()

    def _on_history_error(self, session_id: int, generation: int, error: ClientError) -> None:
        if session_id == self.active_session_id and generation == self._selection_generation:
            self._set_error(error)

    def _on_sent(self, session_id: int, response: MessageResponse) -> None:
        self.sending = False
        self._set_activity("")
        if session_id == self.active_session_id:
            if not any(message.id == response.message_id for message in self.messages):
                self.messages.append(HistoryMessage(response.message_id, "assistant", response.content, response.type, response.plan))
            if response.plan:
                self.current_plan = response.plan
                self.plan_changed.emit()
            self.messages_changed.emit()
        self._emit_busy()
        self.refresh_sessions()

    def _on_send_error(self, session_id: int, error: ClientError) -> None:
        self.sending = False
        self._set_activity("")
        self._emit_busy()
        self._set_error(error)
        if session_id == self.active_session_id:
            self._sync_history(session_id)

    def _sync_history(self, session_id: int) -> None:
        self._selection_generation += 1
        generation = self._selection_generation
        self.api.list_messages(
            session_id,
            lambda messages: self._on_history(session_id, generation, messages),
            lambda sync_error: self._set_error(ClientError(
                sync_error.kind, f"{self.error.message if self.error else '发送失败。'} 状态可能不同步：{sync_error.message}", sync_error.status_code, sync_error.server_code
            )),
        )

    def _on_error(self, error: ClientError) -> None:
        self.booting = False
        self.session_operation_pending = False
        self._emit_busy()
        self._set_error(error)

    def _set_connection(self, state: str) -> None:
        self.connection_state = state
        self.connection_changed.emit(state)
        self.state_changed.emit()

    def _on_stream_event(self, session_id: int, event: dict[str, Any]) -> None:
        if session_id != self.active_session_id or event.get("type") != "status":
            return
        self._set_activity(str(event.get("label") or "Agent 正在工作"))

    def _set_activity(self, value: str) -> None:
        self.agent_activity = value
        self.activity_changed.emit(value)

    def _set_error(self, error: ClientError | None) -> None:
        self.error = error
        self.error_changed.emit(error)
        self.state_changed.emit()

    def _emit_busy(self) -> None:
        self.busy_changed.emit()
        self.state_changed.emit()
