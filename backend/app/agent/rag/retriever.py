from __future__ import annotations

from pathlib import Path

from app.agent.rag.vector_store import ChromaKnowledgeStore


class KnowledgeRetriever:
    def __init__(self, chroma_path: Path, knowledge_path: Path):
        self.store = ChromaKnowledgeStore(chroma_path, knowledge_path)

    def retrieve(self, query: str, top_k: int = 3) -> str:
        results = self.store.search(query, top_k=top_k)
        if not results:
            return "暂无匹配的旅行知识。"
        return "\n\n".join(f"【{item['source']}】\n{item['content']}" for item in results)
