import asyncio
import json
from types import SimpleNamespace
from typing import Annotated, NotRequired, TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from app.agent.checkpointer import checkpointer_context
from app.schemas.itinerary import AgentResponse
from app.schemas.session import SessionCreate
from app.services import message_store
from app.services.agent_service import AgentOutputError, AgentService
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


class StableVersionCheckpointer:
    async def alist(self, config, limit):
        if False:
            yield None

    async def aget_tuple(self, config):
        return SimpleNamespace(
            checkpoint={"channel_versions": {"structured_response": "old-version"}}
        )


class FakeStaleAgent:
    def __init__(self):
        self.state = {
            "messages": [{"id": "old-assistant", "role": "assistant", "content": "上一条回复"}],
            "structured_response": AgentResponse(type="question", content="上一条回复"),
        }
        self.removed_message_ids = []

    async def aget_state(self, config):
        return self.state

    async def ainvoke(self, payload, config):
        self.state["messages"].extend(payload["messages"])
        return self.state

    async def astream_events(self, payload, config, version):
        self.state["messages"].extend(payload["messages"])
        yield {"event": "on_chain_end", "name": "LangGraph", "data": {"output": self.state}}

    async def aupdate_state(self, config, values):
        removed = {message.id for message in values["messages"]}
        self.removed_message_ids.extend(removed)
        self.state["messages"] = [
            message for message in self.state["messages"]
            if message.get("id") not in removed
        ]


class ResponseState(TypedDict):
    messages: Annotated[list, add_messages]
    structured_response: NotRequired[AgentResponse]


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


def test_stream_message_blocks_stale_structured_response_and_rolls_back(tmp_path, monkeypatch):
    database = tmp_path / "stale-stream.db"
    monkeypatch.setattr("app.db.database.settings.app_db_path", database)
    monkeypatch.setattr("app.core.config.settings.app_db_path", database)
    from app.db.database import init_db

    init_db()
    session = create_session(SessionCreate(title="旧响应测试"))
    agent = FakeStaleAgent()
    service = AgentService(agent, StableVersionCheckpointer())

    async def exercise_service():
        return [event async for event in service.stream_message(session.id, "这是本轮新消息")]

    events = asyncio.run(exercise_service())

    assert [event["type"] for event in events] == ["status", "error"]
    assert "没有生成新的有效回复" in events[-1]["message"]
    assert message_store.count_messages(session.id) == 0
    assert len(agent.removed_message_ids) == 1
    assert agent.state["messages"] == [
        {"id": "old-assistant", "role": "assistant", "content": "上一条回复"}
    ]


def test_send_message_blocks_stale_structured_response_and_rolls_back(tmp_path, monkeypatch):
    database = tmp_path / "stale-send.db"
    monkeypatch.setattr("app.db.database.settings.app_db_path", database)
    monkeypatch.setattr("app.core.config.settings.app_db_path", database)
    from app.db.database import init_db

    init_db()
    session = create_session(SessionCreate(title="非流式旧响应测试"))
    agent = FakeStaleAgent()
    service = AgentService(agent, StableVersionCheckpointer())

    with pytest.raises(AgentOutputError, match="没有生成新的有效回复"):
        asyncio.run(service.send_message(session.id, "这是另一条新消息"))

    assert message_store.count_messages(session.id) == 0
    assert len(agent.removed_message_ids) == 1


def test_agent_response_accepts_stringified_plan():
    plan = {
        "destination": "成都",
        "summary": "两日游",
        "travel_days": 2,
        "budget_estimate": 2000,
        "days": [],
        "tips": [],
    }

    response = AgentResponse.model_validate(
        {
            "type": "itinerary",
            "content": "行程已生成",
            "plan": json.dumps(plan, ensure_ascii=False),
        }
    )

    assert response.plan is not None
    assert response.plan.destination == "成都"


def test_real_checkpointer_rejects_unchanged_response_channel(tmp_path, monkeypatch):
    database = tmp_path / "real-checkpoint-app.db"
    monkeypatch.setattr("app.db.database.settings.app_db_path", database)
    monkeypatch.setattr("app.core.config.settings.app_db_path", database)
    from app.db.database import init_db

    init_db()
    session = create_session(SessionCreate(title="真实 checkpoint 测试"))

    async def exercise_service():
        async with checkpointer_context(tmp_path / "real-checkpoints.db") as checkpointer:
            async def respond(state: ResponseState):
                content = state["messages"][-1].content
                if content == "第一轮":
                    return {
                        "structured_response": AgentResponse(
                            type="question",
                            content="第一轮的新回复",
                        )
                    }
                return {}

            builder = StateGraph(ResponseState)
            builder.add_node("respond", respond)
            builder.add_edge(START, "respond")
            builder.add_edge("respond", END)
            graph = builder.compile(checkpointer=checkpointer)
            service = AgentService(graph, checkpointer)

            first = await service.send_message(session.id, "第一轮")
            with pytest.raises(AgentOutputError, match="没有生成新的有效回复"):
                await service.send_message(session.id, "第二轮")
            state = await graph.aget_state({"configurable": {"thread_id": str(session.id)}})
            return first, await service.history(session.id), state.values["messages"]

    first, history, graph_messages = asyncio.run(exercise_service())

    assert first.content == "第一轮的新回复"
    assert [message.content for message in history] == ["第一轮", "第一轮的新回复"]
    assert [message.content for message in graph_messages] == ["第一轮"]
