from __future__ import annotations

from app.agent.checkpointer import FallbackSqliteCheckpointer
from app.agent.graph import MockTravelAgent


# STUDENT TODO 8：补充测试
#
# 任务目标：用可重复的测试证明 Agent、Tool、Memory、RAG 或结构化输出没有被改坏。
#
# 至少新增一项测试：
# 1. 缺少信息时返回 question；
# 2. 完整需求可以返回 itinerary；
# 3. 第二轮消息可以修改已有计划；
# 4. 不同 thread_id 之间不会共享状态；
# 5. 新增 TravelPlan 字段可以被正确解析；
# 6. 新增或修改的 Tool 返回稳定结构。
#
# 运行方式：在 backend 目录执行 pytest -q。


class StubRetriever:
    def retrieve(self, query: str, top_k: int = 3) -> str:
        return "杭州适合慢行，热门景点需要预留休息时间。"


def test_mock_agent_asks_for_missing_information(tmp_path):
    agent = MockTravelAgent(FallbackSqliteCheckpointer(tmp_path / "checkpoints.db"), StubRetriever())
    response = agent.invoke(
        {"messages": [{"role": "user", "content": "我想去杭州玩"}]},
        config={"configurable": {"thread_id": "session-1"}},
    )
    assert response.type == "question"
    assert "几天" in response.content


def test_mock_agent_generates_and_updates_itinerary(tmp_path):
    checkpointer = FallbackSqliteCheckpointer(tmp_path / "checkpoints.db")
    agent = MockTravelAgent(checkpointer, StubRetriever())
    config = {"configurable": {"thread_id": "session-2"}}
    result = agent.invoke(
        {"messages": [{"role": "user", "content": "我想从上海去杭州玩3天，预算4000元，喜欢人文景点"}]},
        config=config,
    )
    assert result.type == "itinerary"
    assert result.plan is not None
    assert len(result.plan.days) == 3

    updated = agent.invoke(
        {"messages": [{"role": "user", "content": "第二天不要安排博物馆，换成轻松一点的路线"}]},
        config=config,
    )
    assert updated.type == "itinerary"
    assert updated.plan is not None
    assert "根据你的要求" in updated.content


def test_checkpoint_survives_new_instance(tmp_path):
    path = tmp_path / "checkpoints.db"
    first = FallbackSqliteCheckpointer(path)
    first.save("persisted", {"messages": [{"role": "user", "content": "hello"}], "plan": None, "profile": {}})
    second = FallbackSqliteCheckpointer(path)
    assert second.load("persisted")["messages"][0]["content"] == "hello"
