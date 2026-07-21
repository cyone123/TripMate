import json

from tripmate_qt.api.client import ApiClient


def test_error_payload_normalization(qapp):
    client = ApiClient("http://example.test/api")
    error = client._http_error(502, b'{"detail":{"code":"AGENT_ERROR","message":"Agent unavailable"}}')

    assert error.kind == "http"
    assert error.status_code == 502
    assert error.server_code == "AGENT_ERROR"
    assert error.message == "Agent unavailable"


def test_non_json_error_payload_is_readable(qapp):
    client = ApiClient("http://example.test/api")
    error = client._http_error(500, b"upstream exploded")

    assert error.message == "后端请求失败（HTTP 500）。"


def test_sse_parser_handles_fragmented_tool_and_message_events(qapp):
    client = ApiClient("http://example.test/api")
    status = {"type": "status", "kind": "tool_start", "label": "正在查询天气信息"}
    message = {
        "type": "message",
        "message": {
            "type": "text",
            "content": "杭州天气不错。",
            "plan": None,
            "tool_calls": ["get_weather"],
            "message_id": "assistant-1",
            "session_id": 1,
        },
    }
    raw = (
        f"data: {json.dumps(status, ensure_ascii=False)}\n\n"
        f"data: {json.dumps(message, ensure_ascii=False)}\n\n"
    ).encode("utf-8")

    class Reply:
        def __init__(self, chunks):
            self.chunks = list(chunks)

        def readAll(self):
            return self.chunks.pop(0)

    state = {"buffer": b"", "response": None, "error": None}
    events = []
    reply = Reply([raw[:17], raw[17:]])
    client._read_stream(reply, state, events.append)
    client._read_stream(reply, state, events.append)

    assert events == [status]
    assert state["response"].content == "杭州天气不错。"
    assert state["response"].tool_calls == ("get_weather",)
