from __future__ import annotations

import aiosqlite
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


@asynccontextmanager
async def checkpointer_context(path: Path) -> AsyncIterator[Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = await aiosqlite.connect(path)
    saver = AsyncSqliteSaver(
        connection,
        serde=JsonPlusSerializer(
            allowed_msgpack_modules=[("app.schemas.itinerary", "AgentResponse")]
        ),
    )
    await saver.setup()
    log_event(logger, "CHECKPOINT_READY", backend="AsyncSqliteSaver", path=path)
    try:
        yield saver
    finally:
        await connection.commit()
        await connection.close()
        log_event(logger, "CHECKPOINT_CLOSED", backend="AsyncSqliteSaver", path=path)
