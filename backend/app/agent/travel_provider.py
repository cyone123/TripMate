"""Compatibility layer for Amap Web API and Amap MCP travel tools."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
import re
import time
from typing import TYPE_CHECKING
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.agent.tools import travel_tools
from app.core.logging import get_logger, log_event

if TYPE_CHECKING:
    from langchain_mcp_adapters.interceptors import (
        MCPToolCallRequest,
        MCPToolCallResult,
    )


logger = get_logger(__name__)

_SENSITIVE_FIELDS = frozenset(
    {"api_key", "apikey", "authorization", "key", "password", "secret", "token"}
)


def _redact(value):
    """Redact credential-like mapping fields before they reach application logs."""
    if hasattr(value, "model_dump"):
        return _redact(value.model_dump())
    if isinstance(value, Mapping):
        return {
            key: "[REDACTED]" if str(key).lower() in _SENSITIVE_FIELDS else _redact(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    if isinstance(value, str):
        return re.sub(
            r"(?i)((?:api[_-]?key|key|password|secret|token)=)[^&\s]+",
            r"\1[REDACTED]",
            value,
        )
    return value


class MCPToolLoggingInterceptor:
    """Emit bounded application logs around every MCP tool invocation."""

    async def __call__(
        self,
        request: MCPToolCallRequest,
        handler: Callable[[MCPToolCallRequest], Awaitable[MCPToolCallResult]],
    ) -> MCPToolCallResult:
        started = time.perf_counter()
        log_event(
            logger,
            "MCP_TOOL_CALL",
            server=request.server_name,
            tool=request.name,
            arguments=_redact(request.args),
        )
        try:
            result = await handler(request)
        except Exception as error:
            log_event(
                logger,
                "MCP_TOOL_ERROR",
                server=request.server_name,
                tool=request.name,
                error_type=type(error).__name__,
                error=_redact(str(error)),
                elapsed_ms=round((time.perf_counter() - started) * 1000, 1),
            )
            raise

        log_event(
            logger,
            "MCP_TOOL_RESULT",
            server=request.server_name,
            tool=request.name,
            result=_redact(result),
            elapsed_ms=round((time.perf_counter() - started) * 1000, 1),
        )
        return result


async def _log_mcp_server_message(params, context) -> None:
    """Mirror MCP server-side logging notifications into application logs."""
    log_event(
        logger,
        "MCP_SERVER_LOG",
        server=context.server_name,
        tool=context.tool_name,
        level=getattr(params, "level", None),
        source=getattr(params, "logger", None),
        data=_redact(getattr(params, "data", None)),
    )


async def _log_mcp_tool_progress(
    progress: float,
    total: float | None,
    message: str | None,
    context,
) -> None:
    """Expose MCP progress notifications in the same log stream as local tools."""
    log_event(
        logger,
        "MCP_TOOL_PROGRESS",
        server=context.server_name,
        tool=context.tool_name,
        progress=progress,
        total=total,
        message=_redact(message),
    )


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
        from langchain_mcp_adapters.callbacks import Callbacks
        from langchain_mcp_adapters.client import MultiServerMCPClient
    except ImportError as exc:  # pragma: no cover - exercised in dependency installs
        raise RuntimeError("langchain-mcp-adapters is required for TRAVEL_TOOL_PROVIDER=mcp") from exc

    url = _mcp_url(settings)
    callbacks = Callbacks(
        on_logging_message=_log_mcp_server_message,
        on_progress=_log_mcp_tool_progress,
    )
    tool_interceptors = [MCPToolLoggingInterceptor()]
    log_event(
        logger,
        "MCP_TOOL_LOGGING_ENABLED",
        server="amap-maps-streamableHTTP",
        interceptor=type(tool_interceptors[0]).__name__,
        callback_types=["on_logging_message", "on_progress"],
    )
    client = MultiServerMCPClient(
        {"amap-maps-streamableHTTP": {"transport": "http", "url": url}},
        callbacks=callbacks,
        tool_interceptors=tool_interceptors,
    )
    tools = await client.get_tools()
    if not tools:
        raise RuntimeError("Amap MCP returned no travel tools")
    log_event(logger, "TRAVEL_TOOLS_READY", provider="mcp", tools=[item.name for item in tools])
    return TravelToolProvider(tools=tools, client=client)
