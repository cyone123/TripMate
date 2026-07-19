from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver

from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


@contextmanager
def checkpointer_context(path: Path) -> Iterator[Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, check_same_thread=False)
    saver = SqliteSaver(
        connection,
        serde=JsonPlusSerializer(
            allowed_msgpack_modules=[("app.schemas.itinerary", "AgentResponse")]
        ),
    )
    saver.setup()
    log_event(logger, "CHECKPOINT_READY", backend="SqliteSaver", path=path)
    try:
        yield saver
    finally:
        connection.commit()
        connection.close()
        log_event(logger, "CHECKPOINT_CLOSED", backend="SqliteSaver", path=path)
