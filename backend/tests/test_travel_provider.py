import asyncio
from types import SimpleNamespace

from app.agent.travel_provider import load_travel_tools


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

    class FakeClient:
        def __init__(self, servers):
            calls["servers"] = servers

        async def get_tools(self):
            return [SimpleNamespace(name="amap_maps_search")]

    # Patch the import path used by the lazy import even when the optional
    # dependency is not installed in the deterministic test environment.
    import sys
    import types

    module = types.ModuleType("langchain_mcp_adapters.client")
    module.MultiServerMCPClient = FakeClient
    package = types.ModuleType("langchain_mcp_adapters")
    package.client = module
    monkeypatch.setitem(sys.modules, "langchain_mcp_adapters", package)
    monkeypatch.setitem(sys.modules, "langchain_mcp_adapters.client", module)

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
    assert provider.client is not None
