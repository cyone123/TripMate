from types import SimpleNamespace

import pytest
from langchain.agents.structured_output import ToolStrategy

from app.agent.graph import build_agent
from app.schemas.itinerary import AgentResponse


class StubRetriever:
    def retrieve(self, query: str, top_k: int = 3) -> str:
        return f"知识库结果：{query}"


def test_agent_requires_provider_credentials():
    settings = SimpleNamespace(openai_api_key="", model_name="gpt-test", openai_base_url="")
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        build_agent(settings, object(), StubRetriever())


def test_agent_is_built_with_real_model_and_tools(monkeypatch):
    calls = {}

    class StubModel:
        pass

    def make_model(**kwargs):
        calls["model_kwargs"] = kwargs
        return StubModel()

    def make_agent(**kwargs):
        calls["agent_kwargs"] = kwargs
        return kwargs

    monkeypatch.setattr("app.agent.graph.ChatOpenAI", make_model)
    monkeypatch.setattr("app.agent.graph.create_agent", make_agent)
    settings = SimpleNamespace(
        openai_api_key="provider-key",
        model_name="gpt-test",
        openai_base_url="https://provider.example/v1",
    )
    checkpointer = object()

    result = build_agent(settings, checkpointer, StubRetriever())

    assert result is calls["agent_kwargs"]
    assert calls["model_kwargs"]["api_key"] == "provider-key"
    assert calls["model_kwargs"]["base_url"] == "https://provider.example/v1"
    assert calls["agent_kwargs"]["checkpointer"] is checkpointer
    response_format = calls["agent_kwargs"]["response_format"]
    assert isinstance(response_format, ToolStrategy)
    assert response_format.schema is AgentResponse
    assert {tool.name for tool in calls["agent_kwargs"]["tools"]} == {
        "get_weather",
        "search_attractions",
        "estimate_transport",
        "retrieve_travel_knowledge",
    }
