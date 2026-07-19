"""Compatibility layer for Amap Web API and Amap MCP travel tools."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.agent.tools import travel_tools
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def _mcp_url(settings) -> str:
    url = getattr(settings, "amap_mcp_url", "")
    if not url:
        raise RuntimeError("AMAP_MCP_URL must be configured when TRAVEL_TOOL_PROVIDER=mcp")
    api_key = getattr(settings, "travel_api_key", "")
    if not api_key:
        return url

    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.setdefault("key", api_key)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


@dataclass(slots=True)
class TravelToolProvider:
    """Resolved tools and the optional MCP client kept alive with the app."""

    tools: list
    client: object | None = None


async def load_travel_tools(settings) -> TravelToolProvider:
    """Load travel tools from the configured backend behind one stable interface."""
    provider = getattr(settings, "travel_tool_provider", "api").strip().lower()
    if provider == "api":
        tools = travel_tools()
        log_event(logger, "TRAVEL_TOOLS_READY", provider="api", tools=[item.name for item in tools])
        return TravelToolProvider(tools=tools)
    if provider != "mcp":
        raise RuntimeError("TRAVEL_TOOL_PROVIDER must be either 'api' or 'mcp'")

    # Import lazily so API-only deployments and deterministic unit tests do not
    # need to initialize MCP transport dependencies.
    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient
    except ImportError as exc:  # pragma: no cover - exercised in dependency installs
        raise RuntimeError("langchain-mcp-adapters is required for TRAVEL_TOOL_PROVIDER=mcp") from exc

    url = _mcp_url(settings)
    client = MultiServerMCPClient(
        {"amap-maps-streamableHTTP": {"transport": "http", "url": url}}
    )
    tools = await client.get_tools()
    if not tools:
        raise RuntimeError("Amap MCP returned no travel tools")
    log_event(logger, "TRAVEL_TOOLS_READY", provider="mcp", tools=[item.name for item in tools])
    return TravelToolProvider(tools=tools, client=client)
