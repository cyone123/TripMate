from __future__ import annotations

from langchain_core.tools import tool

from app.agent.rag.retriever import KnowledgeRetriever
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


def build_knowledge_tool(retriever: KnowledgeRetriever):
    """Create a retriever tool bound to the application's Chroma instance."""

    @tool("retrieve_travel_knowledge")
    def retrieve_travel_knowledge(query: str) -> str:
        """检索目的地文化、景点开放建议、行程节奏和旅行注意事项。"""
        log_event(logger, "RAG_TOOL_CALL", query=query)
        context = retriever.retrieve(query, top_k=3)
        log_event(logger, "RAG_TOOL_RESULT", query=query, context_chars=len(context))
        return context

    return retrieve_travel_knowledge
