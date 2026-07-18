from __future__ import annotations

from datetime import datetime, timezone

from app.db.database import get_connection
from app.schemas.session import SessionCreate, SessionDetail, SessionResponse


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_response(row) -> SessionResponse:
    return SessionResponse(
        id=row["id"],
        title=row["title"],
        destination=row["destination"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def create_session(payload: SessionCreate) -> SessionResponse:
    now = _now()
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO sessions(title, created_at, updated_at) VALUES (?, ?, ?)",
            (payload.title.strip() or "新的旅行计划", now, now),
        )
        session_id = cursor.lastrowid
        row = connection.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return _to_response(row)


def list_sessions() -> list[SessionResponse]:
    with get_connection() as connection:
        rows = connection.execute("SELECT * FROM sessions ORDER BY updated_at DESC").fetchall()
    return [_to_response(row) for row in rows]


def get_session(session_id: int) -> SessionDetail | None:
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if row is None:
        return None
    return SessionDetail(**_to_response(row).model_dump(), message_count=0)


def update_session(session_id: int, *, title: str | None = None, destination: str | None = None) -> None:
    fields: list[str] = ["updated_at = ?"]
    values: list[object] = [_now()]
    if title:
        fields.append("title = ?")
        values.append(title[:80])
    if destination:
        fields.append("destination = ?")
        values.append(destination[:80])
    values.append(session_id)
    with get_connection() as connection:
        connection.execute(f"UPDATE sessions SET {', '.join(fields)} WHERE id = ?", values)


def delete_session(session_id: int) -> bool:
    with get_connection() as connection:
        cursor = connection.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    return cursor.rowcount > 0
