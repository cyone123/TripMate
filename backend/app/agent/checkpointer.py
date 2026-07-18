from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
except ImportError:  # pragma: no cover - depends on optional classroom dependency
    SqliteSaver = None


class FallbackSqliteCheckpointer:
    """Small SQLite-backed compatibility saver used when the optional package is absent."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tripmate_checkpoints (
                    thread_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def load(self, thread_id: str) -> dict[str, Any]:
        with sqlite3.connect(self.path) as connection:
            row = connection.execute(
                "SELECT state_json FROM tripmate_checkpoints WHERE thread_id = ?", (thread_id,)
            ).fetchone()
        return json.loads(row[0]) if row else {"messages": [], "plan": None, "profile": {}}

    def save(self, thread_id: str, state: dict[str, Any]) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """
                INSERT INTO tripmate_checkpoints(thread_id, state_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(thread_id) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (thread_id, json.dumps(state, ensure_ascii=False), datetime.now(timezone.utc).isoformat()),
            )

    def delete_thread(self, thread_id: str) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute("DELETE FROM tripmate_checkpoints WHERE thread_id = ?", (thread_id,))

    def get_state(self, config: dict[str, Any]):
        thread_id = str(config.get("configurable", {}).get("thread_id", ""))
        return self.load(thread_id)


@contextmanager
def checkpointer_context(path: Path) -> Iterator[Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if SqliteSaver is not None:
        with SqliteSaver.from_conn_string(str(path)) as saver:
            yield saver
    else:
        yield FallbackSqliteCheckpointer(path)
