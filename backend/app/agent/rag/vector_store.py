from __future__ import annotations

import hashlib
import re
from pathlib import Path

from app.core.logging import get_logger, log_event
from app.agent.rag.documents import load_markdown_documents


logger = get_logger(__name__)


class SimpleEmbeddingFunction:
    """Deterministic offline embeddings for classroom demos and Chroma."""

    dimension = 96

    def embed(self, text: str) -> list[float]:
        tokens = re.findall(r"[a-zA-Z0-9]+|[\u4e00-\u9fff]", text.lower())
        vector = [0.0] * self.dimension
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:2], "big") % self.dimension
            vector[index] += 1.0
        norm = sum(value * value for value in vector) ** 0.5 or 1.0
        return [value / norm for value in vector]


class ChromaKnowledgeStore:
    def __init__(self, path: Path, knowledge_path: Path):
        self.path = path
        self.knowledge_path = knowledge_path
        self.embedding = SimpleEmbeddingFunction()
        self.collection = None
        try:
            import chromadb

            client = chromadb.PersistentClient(path=str(path))
            self.collection = client.get_or_create_collection(name="travel_knowledge")
            log_event(logger, "RAG_VECTOR_STORE_READY", backend="chroma", path=path, collection="travel_knowledge")
        except Exception as error:
            self.collection = None
            log_event(logger, "RAG_VECTOR_STORE_FALLBACK", backend="keyword", error=error)
        self._ensure_index()

    def _documents(self) -> list[tuple[str, str]]:
        return load_markdown_documents(self.knowledge_path)

    def _ensure_index(self) -> None:
        documents = self._documents()
        if not documents or self.collection is None:
            log_event(logger, "RAG_INDEX_SKIP", document_count=len(documents), has_collection=bool(self.collection))
            return
        self.collection.upsert(
            ids=[item[0] for item in documents],
            documents=[item[1] for item in documents],
            metadatas=[{"source": item[0]} for item in documents],
            embeddings=[self.embedding.embed(item[1]) for item in documents],
        )
        log_event(logger, "RAG_INDEX_READY", document_count=len(documents), sources=[item[0] for item in documents])

    def search(self, query: str, top_k: int = 3) -> list[dict[str, str]]:
        log_event(logger, "RAG_SEARCH", query=query, top_k=top_k, backend="chroma" if self.collection is not None else "keyword")
        if self.collection is not None and self.collection.count():
            result = self.collection.query(
                query_embeddings=[self.embedding.embed(query)],
                n_results=min(top_k, self.collection.count()),
            )
            documents = result.get("documents", [[]])[0]
            metadatas = result.get("metadatas", [[]])[0]
            results = [
                {"source": metadata.get("source", "knowledge"), "content": content}
                for content, metadata in zip(documents, metadatas)
            ]
            log_event(logger, "RAG_SEARCH_RESULT", hit_count=len(results), sources=[item["source"] for item in results])
            return results

        query_chars = set(query)
        scored = []
        for source, content in self._documents():
            score = sum(1 for char in query_chars if char in content)
            scored.append((score, source, content))
        scored.sort(reverse=True)
        results = [{"source": source, "content": content} for score, source, content in scored[:top_k] if score > 0]
        log_event(logger, "RAG_SEARCH_RESULT", hit_count=len(results), sources=[item["source"] for item in results])
        return results
