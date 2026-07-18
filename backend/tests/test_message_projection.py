from __future__ import annotations

from app.agent.checkpointer import FallbackSqliteCheckpointer
from app.schemas.itinerary import AgentResponse
from app.schemas.session import SessionCreate
from app.services.agent_service import AgentService
from app.services.session_service import create_session


class FakeStructuredAgent:
    def invoke(self, payload, config):
        return {
            "messages": [{"role": "user", "content": payload["messages"][-1]["content"]}, {"role": "assistant", "content": ""}],
            "structured_response": AgentResponse(type="question", content="请告诉我预算。"),
        }


def test_real_style_structured_response_is_projected_for_history(tmp_path, monkeypatch):
    database = tmp_path / "app.db"
    checkpoint = tmp_path / "checkpoint.db"
    monkeypatch.setattr("app.db.database.settings.app_db_path", database)
    monkeypatch.setattr("app.core.config.settings.app_db_path", database)
    from app.db.database import init_db

    init_db()
    session = create_session(SessionCreate(title="投影测试"))
    service = AgentService(FakeStructuredAgent(), FallbackSqliteCheckpointer(checkpoint))
    service.send_message(session.id, "杭州两天")
    history = service.history(session.id)
    assert [item.role for item in history] == ["user", "assistant"]
    assert history[-1].content == "请告诉我预算。"
    assert history[-1].response_type == "question"
