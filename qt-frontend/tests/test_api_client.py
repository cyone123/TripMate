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
