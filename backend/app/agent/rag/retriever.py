from __future__ import annotations

from pathlib import Path

from app.core.logging import get_logger, log_event
from app.core.config import settings as default_settings
from app.agent.rag.vector_store import ChromaKnowledgeStore


logger = get_logger(__name__)


class KnowledgeRetriever:
    def __init__(self, chroma_path: Path, knowledge_path: Path, app_settings=default_settings):
        self.store = ChromaKnowledgeStore(chroma_path, knowledge_path, app_settings)

    def retrieve(self, query: str, top_k: int = 3) -> str:
        results = self.store.search(query, top_k=top_k)
        if not results:
            log_event(logger, "RAG_RETRIEVE_EMPTY", query=query, top_k=top_k)
            return "暂无匹配的旅行知识。"
        context = "\n\n".join(f"【{item['source']}】\n{item['content']}" for item in results)
        log_event(logger, "RAG_RETRIEVE_CONTEXT", query=query, hit_count=len(results), context_chars=len(context), sources=[item["source"] for item in results])
        return context
