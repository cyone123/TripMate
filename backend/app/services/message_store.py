from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from app.core.logging import get_logger, log_event
from app.db.database import get_connection
from app.schemas.itinerary import TravelPlan
from app.schemas.message import HistoryMessage


logger = get_logger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_message(
    session_id: int,
    *,
    role: str,
    content: str,
    response_type: str | None = None,
    plan: TravelPlan | dict | None = None,
    message_id: str | None = None,
    created_at: str | None = None,
) -> str:
    message_id = message_id or str(uuid.uuid4())
    plan_json = None
    if plan is not None:
        plan_json = json.dumps(
            plan.model_dump() if isinstance(plan, TravelPlan) else plan,
            ensure_ascii=False,
        )
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO session_messages
                (id, session_id, role, content, response_type, plan_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (message_id, session_id, role, content, response_type, plan_json, created_at or _now()),
        )
    log_event(
        logger,
        "MESSAGE_PROJECTION_SAVE",
        session_id=session_id,
        message_id=message_id,
        role=role,
        response_type=response_type,
        has_plan=bool(plan),
    )
    return message_id


def list_messages(session_id: int, limit: int = 100) -> list[HistoryMessage]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, role, content, response_type, plan_json
            FROM session_messages
            WHERE session_id = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (session_id,),
        ).fetchall()
    rows = rows[-limit:]
    result = []
    for row in rows:
        plan = json.loads(row["plan_json"]) if row["plan_json"] else None
        result.append(
            HistoryMessage(
                id=row["id"],
                role=row["role"],
                content=row["content"],
                response_type=row["response_type"],
                plan=plan,
            )
        )
    log_event(logger, "MESSAGE_PROJECTION_READ", session_id=session_id, message_count=len(result), limit=limit)
    return result


def count_messages(session_id: int) -> int:
    with get_connection() as connection:
        return connection.execute(
            "SELECT COUNT(*) FROM session_messages WHERE session_id = ?", (session_id,)
        ).fetchone()[0]


def has_messages(session_id: int) -> bool:
    return count_messages(session_id) > 0


def delete_message(session_id: int, message_id: str) -> bool:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM session_messages WHERE session_id = ? AND id = ?",
            (session_id, message_id),
        )
    deleted = cursor.rowcount > 0
    log_event(
        logger,
        "MESSAGE_PROJECTION_DELETE",
        session_id=session_id,
        message_id=message_id,
        deleted=deleted,
    )
    return deleted
