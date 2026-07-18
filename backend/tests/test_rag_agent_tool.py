from __future__ import annotations

from app.agent.graph import build_real_agent_tools


class StubRetriever:
    def retrieve(self, query: str, top_k: int = 3) -> str:
        return f"知识库结果：{query}"


def test_real_agent_tool_set_contains_rag_tool():
    names = [tool.name for tool in build_real_agent_tools(StubRetriever())]
    assert "retrieve_travel_knowledge" in names
