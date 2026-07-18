from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from app.agent.rag.documents import load_markdown_documents
from app.core.config import settings as default_settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


class SimpleEmbeddingFunction:
    """Deterministic offline embeddings for classroom demos and tests."""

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


class EmbeddingProvider:
    """Switch between real OpenAI-compatible embeddings and an offline fallback."""

    def __init__(self, app_settings=default_settings):
        self.settings = app_settings
        self.simple = SimpleEmbeddingFunction()
        self.client: Any | None = None
        self.mode = "mock"
        self.model_name = "simple-hash-96"
        self._try_build_real_client()

    def _try_build_real_client(self) -> None:
        if self.settings.embedding_mock_mode:
            log_event(logger, "EMBEDDING_PROVIDER", mode="mock", reason="embedding_mock_mode=true", model=self.model_name)
            return
        if not self.settings.embedding_api_key:
            log_event(logger, "EMBEDDING_PROVIDER_FALLBACK", reason="embedding_api_key_missing", mode="mock")
            return
        try:
            from langchain_openai import OpenAIEmbeddings

            kwargs = {
                "model": self.settings.embedding_model,
                "api_key": self.settings.embedding_api_key,
            }
            if self.settings.embedding_base_url:
                kwargs["base_url"] = self.settings.embedding_base_url
            self.client = OpenAIEmbeddings(**kwargs)
            self.mode = "real"
            self.model_name = self.settings.embedding_model
            log_event(logger, "EMBEDDING_PROVIDER", mode="real", model=self.model_name)
        except Exception as error:
            log_event(logger, "EMBEDDING_PROVIDER_FALLBACK", reason="client_init_failed", error=error, mode="mock")

    def use_mock(self, reason: str) -> None:
        self.client = None
        self.mode = "mock"
        self.model_name = "simple-hash-96"
        log_event(logger, "EMBEDDING_PROVIDER_FALLBACK", reason=reason, mode="mock", model=self.model_name)

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        if self.client is not None:
            return self.client.embed_documents(documents)
        return [self.simple.embed(document) for document in documents]

    def embed_query(self, query: str) -> list[float]:
        if self.client is not None:
            return self.client.embed_query(query)
        return self.simple.embed(query)


class ChromaKnowledgeStore:
    def __init__(self, path: Path, knowledge_path: Path, app_settings=default_settings):
        self.path = path
        self.knowledge_path = knowledge_path
        self.settings = app_settings
        self.embedding = EmbeddingProvider(app_settings)
        self.client = None
        self.collection = None
        self.collection_name = self._collection_name()
        try:
            import chromadb

            self.client = chromadb.PersistentClient(path=str(path))
            self.collection = self.client.get_or_create_collection(name=self.collection_name)
            log_event(
                logger,
                "RAG_VECTOR_STORE_READY",
                backend="chroma",
                path=path,
                collection=self.collection_name,
                embedding_mode=self.embedding.mode,
                embedding_model=self.embedding.model_name,
            )
        except Exception as error:
            self.client = None
            self.collection = None
            log_event(logger, "RAG_VECTOR_STORE_FALLBACK", backend="keyword", error=error)
        self._ensure_index()

    def _collection_name(self) -> str:
        return f"{self.settings.chroma_collection}_{self.embedding.mode}"

    def _switch_to_mock(self, reason: str) -> None:
        self.embedding.use_mock(reason)
        self.collection_name = self._collection_name()
        if self.client is not None:
            self.collection = self.client.get_or_create_collection(name=self.collection_name)
        log_event(logger, "RAG_COLLECTION_SWITCH", collection=self.collection_name, embedding_mode=self.embedding.mode)

    def _documents(self) -> list[tuple[str, str]]:
        return load_markdown_documents(self.knowledge_path)

    def _ensure_index(self) -> None:
        documents = self._documents()
        if not documents or self.collection is None:
            log_event(logger, "RAG_INDEX_SKIP", document_count=len(documents), has_collection=bool(self.collection))
            return
        try:
            vectors = self.embedding.embed_documents([item[1] for item in documents])
        except Exception as error:
            if self.embedding.mode != "real":
                raise
            self._switch_to_mock(f"document_embedding_failed: {error}")
            vectors = self.embedding.embed_documents([item[1] for item in documents])
        self.collection.upsert(
            ids=[item[0] for item in documents],
            documents=[item[1] for item in documents],
            metadatas=[{"source": item[0]} for item in documents],
            embeddings=vectors,
        )
        log_event(
            logger,
            "RAG_INDEX_READY",
            document_count=len(documents),
            sources=[item[0] for item in documents],
            collection=self.collection_name,
            embedding_mode=self.embedding.mode,
            embedding_model=self.embedding.model_name,
        )

    def search(self, query: str, top_k: int = 3) -> list[dict[str, str]]:
        log_event(
            logger,
            "RAG_SEARCH",
            query=query,
            top_k=top_k,
            backend="chroma" if self.collection is not None else "keyword",
            embedding_mode=self.embedding.mode,
        )
        if self.collection is not None and self.collection.count():
            try:
                query_embedding = self.embedding.embed_query(query)
            except Exception as error:
                if self.embedding.mode != "real":
                    raise
                self._switch_to_mock(f"query_embedding_failed: {error}")
                self._ensure_index()
                query_embedding = self.embedding.embed_query(query)
            result = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, self.collection.count()),
            )
            documents = result.get("documents", [[]])[0]
            metadatas = result.get("metadatas", [[]])[0]
            results = [
                {"source": metadata.get("source", "knowledge"), "content": content}
                for content, metadata in zip(documents, metadatas)
            ]
            log_event(
                logger,
                "RAG_SEARCH_RESULT",
                hit_count=len(results),
                sources=[item["source"] for item in results],
                embedding_mode=self.embedding.mode,
            )
            return results

        query_chars = set(query)
        scored = []
        for source, content in self._documents():
            score = sum(1 for char in query_chars if char in content)
            scored.append((score, source, content))
        scored.sort(reverse=True)
        results = [{"source": source, "content": content} for score, source, content in scored[:top_k] if score > 0]
        log_event(logger, "RAG_SEARCH_RESULT", hit_count=len(results), sources=[item["source"] for item in results], embedding_mode="keyword")
        return results
