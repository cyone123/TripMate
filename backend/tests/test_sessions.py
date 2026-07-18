from __future__ import annotations

from app.db.database import get_connection, init_db
from app.schemas.session import SessionCreate
from app.services.session_service import create_session, delete_session, list_sessions


def test_session_crud(tmp_path, monkeypatch):
    database = tmp_path / "app.db"
    monkeypatch.setattr("app.db.database.settings.app_db_path", database)
    init_db()
    created = create_session(SessionCreate(title="测试旅行"))
    assert created.title == "测试旅行"
    assert len(list_sessions()) == 1
    assert delete_session(created.id) is True
    with get_connection(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
