from __future__ import annotations

from pathlib import Path

import chromadb
from langchain_openai import OpenAIEmbeddings

from app.agent.rag.documents import load_markdown_documents
from app.core.config import settings as default_settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


class EmbeddingProvider:
    """OpenAI-compatible embedding provider used by the knowledge store."""

    def __init__(self, app_settings=default_settings):
        if not app_settings.embedding_api_key:
            raise RuntimeError("EMBEDDING_API_KEY or OPENAI_API_KEY must be configured for RAG")

        kwargs = {
            "model": app_settings.embedding_model,
            "api_key": app_settings.embedding_api_key,
        }
        if app_settings.embedding_base_url:
            kwargs["base_url"] = app_settings.embedding_base_url
        self.client = OpenAIEmbeddings(**kwargs, check_embedding_ctx_length=False)
        self.model_name = app_settings.embedding_model
        log_event(logger, "EMBEDDING_PROVIDER_READY", model=self.model_name)

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        return self.client.embed_documents(documents)

    def embed_query(self, query: str) -> list[float]:
        return self.client.embed_query(query)


class ChromaKnowledgeStore:
    def __init__(self, path: Path, knowledge_path: Path, app_settings=default_settings):
        self.path = path
        self.knowledge_path = knowledge_path
        self.settings = app_settings
        self.embedding = EmbeddingProvider(app_settings)
        self.client = chromadb.PersistentClient(path=str(path))
        self.collection_name = app_settings.chroma_collection
        self.collection = self.client.get_or_create_collection(name=self.collection_name)
        log_event(
            logger,
            "RAG_VECTOR_STORE_READY",
            backend="chroma",
            path=path,
            collection=self.collection_name,
            embedding_model=self.embedding.model_name,
        )
        # self._ensure_index()

    def _documents(self) -> list[tuple[str, str]]:
        return load_markdown_documents(self.knowledge_path)

    def _ensure_index(self) -> None:
        documents = self._documents()
        if not documents:
            log_event(logger, "RAG_INDEX_SKIP", document_count=0)
            return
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
            embedding_model=self.embedding.model_name,
        )

    def search(self, query: str, top_k: int = 3) -> list[dict[str, str]]:
        count = self.collection.count()
        log_event(logger, "RAG_SEARCH", query=query, top_k=top_k, backend="chroma")
        if count == 0:
            log_event(logger, "RAG_SEARCH_RESULT", hit_count=0, sources=[])
            return []

        result = self.collection.query(
            query_embeddings=[self.embedding.embed_query(query)],
            n_results=min(top_k, count),
        )
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        results = [
            {"source": (metadata or {}).get("source", "knowledge"), "content": content}
            for content, metadata in zip(documents, metadatas)
        ]
        log_event(
            logger,
            "RAG_SEARCH_RESULT",
            hit_count=len(results),
            sources=[item["source"] for item in results],
        )
        return results
