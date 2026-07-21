import asyncio

from app.schemas.itinerary import AgentResponse
from app.schemas.session import SessionCreate
from app.services.agent_service import AgentService
from app.services.session_service import create_session


class FakeStructuredAgent:
    def invoke(self, payload, config):
        raise AssertionError("AgentService must not use sync invocation")

    async def ainvoke(self, payload, config):
        return {
            "messages": [
                {"role": "user", "content": payload["messages"][-1]["content"]},
                {"role": "assistant", "content": ""},
            ],
            "structured_response": AgentResponse(type="question", content="请告诉我预算。"),
        }


class FakeStreamingAgent:
    def __init__(self):
        self.config = None

    async def astream_events(self, payload, config, version):
        self.config = (payload, config, version)
        yield {"event": "on_tool_start", "name": "get_weather", "data": {"input": {"city": "杭州"}}}
        yield {"event": "on_tool_end", "name": "get_weather", "data": {"output": "晴"}}
        yield {
            "event": "on_chain_end",
            "name": "LangGraph",
            "data": {"output": {"structured_response": AgentResponse(type="text", content="杭州天气不错。")}},
        }


def test_structured_response_is_projected_for_history(tmp_path, monkeypatch):
    database = tmp_path / "app.db"
    monkeypatch.setattr("app.db.database.settings.app_db_path", database)
    monkeypatch.setattr("app.core.config.settings.app_db_path", database)
    from app.db.database import init_db

    init_db()
    session = create_session(SessionCreate(title="投影测试"))
    service = AgentService(FakeStructuredAgent(), object())

    async def exercise_service():
        await service.send_message(session.id, "杭州两天")
        return await service.history(session.id)

    history = asyncio.run(exercise_service())
    assert [item.role for item in history] == ["user", "assistant"]
    assert history[-1].content == "请告诉我预算。"
    assert history[-1].response_type == "question"


def test_stream_message_emits_tool_lifecycle_and_final_response(tmp_path, monkeypatch):
    database = tmp_path / "stream.db"
    monkeypatch.setattr("app.db.database.settings.app_db_path", database)
    monkeypatch.setattr("app.core.config.settings.app_db_path", database)
    from app.db.database import init_db

    init_db()
    session = create_session(SessionCreate(title="流式测试"))
    agent = FakeStreamingAgent()
    service = AgentService(agent, object())

    async def exercise_service():
        return [event async for event in service.stream_message(session.id, "杭州天气")]

    events = asyncio.run(exercise_service())
    assert [event["kind"] for event in events[:3]] == ["thinking", "tool_start", "tool_end"]
    assert events[1]["label"] == "正在查询天气信息"
    assert events[2]["label"] == "已完成天气信息查询"
    assert events[-1]["type"] == "message"
    assert events[-1]["message"]["content"] == "杭州天气不错。"
    assert agent.config[1]["configurable"]["thread_id"] == str(session.id)
    assert agent.config[2] == "v2"
