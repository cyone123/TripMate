import asyncio
from types import SimpleNamespace

from app.agent.travel_provider import (
    MCPToolLoggingInterceptor,
    _log_mcp_server_message,
    _log_mcp_tool_progress,
    load_travel_tools,
)


def test_api_provider_uses_existing_tools():
    settings = SimpleNamespace(travel_tool_provider="api")
    provider = asyncio.run(load_travel_tools(settings))
    assert {item.name for item in provider.tools} == {
        "get_weather",
        "search_attractions",
        "estimate_transport",
    }
    assert provider.client is None


def test_mcp_provider_loads_tools_and_appends_key(monkeypatch):
    calls = {}
    events = []

    class FakeClient:
        def __init__(self, servers, **kwargs):
            calls["servers"] = servers
            calls["kwargs"] = kwargs

        async def get_tools(self):
            return [SimpleNamespace(name="amap_maps_search")]

    # Patch the import path used by the lazy import even when the optional
    # dependency is not installed in the deterministic test environment.
    import sys
    import types

    callbacks_module = types.ModuleType("langchain_mcp_adapters.callbacks")

    class FakeCallbacks:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    callbacks_module.Callbacks = FakeCallbacks
    module = types.ModuleType("langchain_mcp_adapters.client")
    module.MultiServerMCPClient = FakeClient
    package = types.ModuleType("langchain_mcp_adapters")
    package.client = module
    package.callbacks = callbacks_module
    monkeypatch.setitem(sys.modules, "langchain_mcp_adapters", package)
    monkeypatch.setitem(sys.modules, "langchain_mcp_adapters.client", module)
    monkeypatch.setitem(sys.modules, "langchain_mcp_adapters.callbacks", callbacks_module)
    monkeypatch.setattr(
        "app.agent.travel_provider.log_event",
        lambda logger, event, **fields: events.append((event, fields)),
    )

    settings = SimpleNamespace(
        travel_tool_provider="mcp",
        amap_mcp_url="https://mcp.amap.com/mcp?foo=bar",
        travel_api_key="test-key",
    )
    provider = asyncio.run(load_travel_tools(settings))
    server = calls["servers"]["amap-maps-streamableHTTP"]
    assert server["transport"] == "http"
    assert "foo=bar" in server["url"]
    assert "key=test-key" in server["url"]
    assert calls["kwargs"]["callbacks"].kwargs["on_logging_message"] is _log_mcp_server_message
    assert calls["kwargs"]["callbacks"].kwargs["on_progress"] is _log_mcp_tool_progress
    assert len(calls["kwargs"]["tool_interceptors"]) == 1
    assert provider.client is not None
    assert [event[0] for event in events] == ["MCP_TOOL_LOGGING_ENABLED", "TRAVEL_TOOLS_READY"]
    assert events[0][1]["interceptor"] == "MCPToolLoggingInterceptor"


def test_mcp_tool_logging_interceptor_logs_call_and_result(monkeypatch):
    events = []

    def capture_event(logger, event, **fields):
        events.append((event, fields))

    monkeypatch.setattr("app.agent.travel_provider.log_event", capture_event)

    async def handler(request):
        return {"key": "should-not-be-logged", "places": ["西湖"]}

    request = SimpleNamespace(
        server_name="amap-maps-streamableHTTP",
        name="maps_text_search",
        args={"city": "杭州", "key": "secret-key"},
    )
    result = asyncio.run(MCPToolLoggingInterceptor()(request, handler))

    assert result["places"] == ["西湖"]
    assert [event[0] for event in events] == ["MCP_TOOL_CALL", "MCP_TOOL_RESULT"]
    assert events[0][1]["tool"] == "maps_text_search"
    assert events[0][1]["arguments"]["key"] == "[REDACTED]"
    assert events[1][1]["result"]["key"] == "[REDACTED]"


def test_mcp_tool_logging_interceptor_logs_and_reraises_errors(monkeypatch):
    events = []
    monkeypatch.setattr(
        "app.agent.travel_provider.log_event",
        lambda logger, event, **fields: events.append((event, fields)),
    )

    async def handler(request):
        raise RuntimeError("MCP unavailable")

    request = SimpleNamespace(server_name="amap", name="maps_search", args={})
    try:
        asyncio.run(MCPToolLoggingInterceptor()(request, handler))
    except RuntimeError as error:
        assert str(error) == "MCP unavailable"
    else:
        raise AssertionError("MCP tool errors must be re-raised")

    assert [event[0] for event in events] == ["MCP_TOOL_CALL", "MCP_TOOL_ERROR"]


def test_mcp_tool_logging_callbacks_emit_application_logs(monkeypatch):
    events = []
    monkeypatch.setattr(
        "app.agent.travel_provider.log_event",
        lambda logger, event, **fields: events.append((event, fields)),
    )

    params = SimpleNamespace(level="info", logger="amap.server", data={"key": "secret"})
    context = SimpleNamespace(server_name="amap", tool_name="maps_search")

    asyncio.run(_log_mcp_server_message(params, context))
    asyncio.run(_log_mcp_tool_progress(0.5, 1.0, "fetching key=secret", context))

    assert [event[0] for event in events] == ["MCP_SERVER_LOG", "MCP_TOOL_PROGRESS"]
    assert events[0][1]["data"]["key"] == "[REDACTED]"
    assert events[1][1]["message"] == "fetching key=[REDACTED]"
