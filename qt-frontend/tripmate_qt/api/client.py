"""Non-blocking Qt Network client for TripMate's public FastAPI routes."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from PyQt5.QtCore import QObject, QTimer, QUrl
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from tripmate_qt.api.errors import ClientError
from tripmate_qt.domain.models import HistoryMessage, MessageResponse, PayloadError, Session

Success = Callable[[Any], None]
Failure = Callable[[ClientError], None]
StreamEvent = Callable[[dict[str, Any]], None]


class ApiClient(QObject):
    """Makes cancellable asynchronous requests without blocking Qt's event loop."""

    def __init__(self, base_url: str, timeout_ms: int = 150_000, parent: QObject | None = None):
        super().__init__(parent)
        self._base_url = base_url.rstrip("/")
        self._timeout_ms = timeout_ms
        self._manager = QNetworkAccessManager(self)
        self._running: dict[QNetworkReply, QTimer] = {}

    def cancel_all(self) -> None:
        for reply in list(self._running):
            reply.abort()

    def health(self, success: Success, failure: Failure) -> None:
        self._request("GET", "/health", success, failure)

    def list_sessions(self, success: Success, failure: Failure) -> None:
        self._request("GET", "/sessions", lambda value: success(self._sessions(value)), failure)

    def create_session(self, title: str, success: Success, failure: Failure) -> None:
        self._request("POST", "/sessions", success, failure, {"title": title}, Session.from_json)

    def get_session(self, session_id: int, success: Success, failure: Failure) -> None:
        self._request("GET", f"/sessions/{session_id}", success, failure, parser=Session.from_json)

    def delete_session(self, session_id: int, success: Success, failure: Failure) -> None:
        self._request("DELETE", f"/sessions/{session_id}", success, failure)

    def list_messages(self, session_id: int, success: Success, failure: Failure) -> None:
        self._request("GET", f"/sessions/{session_id}/messages", lambda value: success(self._messages(value)), failure)

    def send_message(self, session_id: int, content: str, success: Success, failure: Failure) -> None:
        self._request("POST", f"/sessions/{session_id}/messages", success, failure, {"content": content}, MessageResponse.from_json)

    def send_message_stream(
        self,
        session_id: int,
        content: str,
        event: StreamEvent,
        success: Success,
        failure: Failure,
    ) -> None:
        request = QNetworkRequest(QUrl(f"{self._base_url}/sessions/{session_id}/messages/stream"))
        request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
        request.setRawHeader(b"Accept", b"text/event-stream")
        raw_body = json.dumps({"content": content}, ensure_ascii=False).encode("utf-8")
        reply = self._manager.post(request, raw_body)
        timer = QTimer(reply)
        timer.setSingleShot(True)
        timer.timeout.connect(reply.abort)
        timer.start(self._timeout_ms)
        self._running[reply] = timer
        state: dict[str, Any] = {"buffer": b"", "response": None, "error": None}
        reply.readyRead.connect(lambda: self._read_stream(reply, state, event))
        reply.finished.connect(lambda: self._finish_stream(reply, state, event, success, failure))

    def _read_stream(self, reply: QNetworkReply, state: dict[str, Any], event: StreamEvent) -> None:
        state["buffer"] += bytes(reply.readAll())
        while b"\n\n" in state["buffer"]:
            block, state["buffer"] = state["buffer"].split(b"\n\n", 1)
            data_lines = [line[5:].lstrip() for line in block.splitlines() if line.startswith(b"data:")]
            if not data_lines:
                continue
            try:
                payload = json.loads(b"\n".join(data_lines).decode("utf-8"))
                if not isinstance(payload, dict):
                    raise PayloadError("流式事件必须是对象。")
                if payload.get("type") == "status":
                    event(payload)
                elif payload.get("type") == "message":
                    state["response"] = MessageResponse.from_json(payload.get("message"))
                elif payload.get("type") == "error":
                    state["error"] = ClientError("agent", str(payload.get("message") or "Agent 暂时无法完成请求。"))
            except (UnicodeDecodeError, json.JSONDecodeError, PayloadError, KeyError) as error:
                state["error"] = ClientError("invalid_payload", f"后端流式事件无法识别：{error}")

    def _finish_stream(
        self,
        reply: QNetworkReply,
        state: dict[str, Any],
        event: StreamEvent,
        success: Success,
        failure: Failure,
    ) -> None:
        self._read_stream(reply, state, event)
        timer = self._running.pop(reply, None)
        timed_out = bool(timer and not timer.isActive())
        if timer:
            timer.stop()
        status = reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)
        status_code = int(status) if status is not None else None
        network_error = reply.error()
        remaining = state["buffer"].strip()
        if remaining and state["error"] is None:
            state["error"] = ClientError("invalid_payload", "后端流式响应不完整。")
        reply.deleteLater()
        if status_code is not None and not 200 <= status_code < 300:
            failure(self._http_error(status_code, remaining))
        elif network_error != QNetworkReply.NoError:
            if network_error == QNetworkReply.OperationCanceledError and timed_out:
                failure(ClientError("timeout", "请求超时，请稍后重试。"))
            elif network_error == QNetworkReply.OperationCanceledError:
                failure(ClientError("cancelled", "请求已取消。"))
            else:
                failure(ClientError("offline", "无法连接后端服务，请确认服务已启动。", status_code))
        elif state["error"] is not None:
            failure(state["error"])
        elif state["response"] is not None:
            success(state["response"])
        else:
            failure(ClientError("invalid_payload", "Agent 未返回有效响应。"))

    def _request(
        self, method: str, path: str, success: Success, failure: Failure,
        body: dict[str, Any] | None = None, parser: Callable[[Any], Any] | None = None,
    ) -> None:
        request = QNetworkRequest(QUrl(f"{self._base_url}{path}"))
        request.setHeader(QNetworkRequest.ContentTypeHeader, "application/json")
        raw_body = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else b""
        if method == "GET":
            reply = self._manager.get(request)
        elif method == "POST":
            reply = self._manager.post(request, raw_body)
        elif method == "DELETE":
            reply = self._manager.deleteResource(request)
        else:
            raise ValueError(f"Unsupported HTTP method: {method}")
        timer = QTimer(reply)
        timer.setSingleShot(True)
        timer.timeout.connect(reply.abort)
        timer.start(self._timeout_ms)
        self._running[reply] = timer
        reply.finished.connect(lambda: self._finish(reply, success, failure, parser))

    def _finish(
        self, reply: QNetworkReply, success: Success, failure: Failure,
        parser: Callable[[Any], Any] | None,
    ) -> None:
        timer = self._running.pop(reply, None)
        timed_out = bool(timer and not timer.isActive())
        if timer:
            timer.stop()
        status = reply.attribute(QNetworkRequest.HttpStatusCodeAttribute)
        status_code = int(status) if status is not None else None
        raw = bytes(reply.readAll())
        network_error = reply.error()
        reply.deleteLater()
        # Qt marks HTTP 4xx/5xx as network errors too. Preserve the server's
        # structured error whenever an HTTP status is available.
        if status_code is not None and not 200 <= status_code < 300:
            failure(self._http_error(status_code, raw))
            return
        if network_error != QNetworkReply.NoError:
            if network_error == QNetworkReply.OperationCanceledError and timed_out:
                failure(ClientError("timeout", "请求超时，请稍后重试。"))
            elif network_error == QNetworkReply.OperationCanceledError:
                failure(ClientError("cancelled", "请求已取消。"))
            else:
                failure(ClientError("offline", "无法连接后端服务，请确认服务已启动。", status_code))
            return
        if status_code == 204:
            success(None)
            return
        try:
            value = json.loads(raw.decode("utf-8"))
            success(parser(value) if parser else value)
        except (UnicodeDecodeError, json.JSONDecodeError, PayloadError, KeyError) as error:
            failure(ClientError("invalid_payload", f"后端返回的数据无法识别：{error}"))

    @staticmethod
    def _http_error(status_code: int, raw: bytes) -> ClientError:
        try:
            payload = json.loads(raw.decode("utf-8"))
            detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            if isinstance(detail, dict):
                return ClientError("http", str(detail.get("message", "后端请求失败。")), status_code, detail.get("code"))
            if isinstance(detail, str):
                return ClientError("http", detail, status_code)
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
        return ClientError("http", f"后端请求失败（HTTP {status_code}）。", status_code)

    @staticmethod
    def _sessions(payload: Any) -> list[Session]:
        if not isinstance(payload, list):
            raise PayloadError("会话列表必须是列表。")
        return [Session.from_json(value) for value in payload]

    @staticmethod
    def _messages(payload: Any) -> list[HistoryMessage]:
        if not isinstance(payload, list):
            raise PayloadError("消息历史必须是列表。")
        return [HistoryMessage.from_json(value) for value in payload]
