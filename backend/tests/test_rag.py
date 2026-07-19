from app.agent.rag.retriever import KnowledgeRetriever


class StubEmbeddings:
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def embed_documents(self, documents):
        return [[float(index + 1), 0.0, 0.0] for index, _ in enumerate(documents)]

    def embed_query(self, query):
        return [1.0, 0.0, 0.0]


def test_knowledge_retriever_reads_markdown(tmp_path, monkeypatch):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "demo.md").write_text("杭州适合慢行和西湖散步。", encoding="utf-8")
    monkeypatch.setattr("app.agent.rag.vector_store.OpenAIEmbeddings", StubEmbeddings)
    monkeypatch.setattr("app.agent.rag.vector_store.default_settings.embedding_api_key", "test-key")
    retriever = KnowledgeRetriever(tmp_path / "chroma", knowledge)
    assert "杭州" in retriever.retrieve("杭州慢行")
