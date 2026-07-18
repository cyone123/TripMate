from app.agent.rag.retriever import KnowledgeRetriever


def test_knowledge_retriever_reads_markdown(tmp_path):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "demo.md").write_text("杭州适合慢行和西湖散步。", encoding="utf-8")
    retriever = KnowledgeRetriever(tmp_path / "chroma", knowledge)
    assert "杭州" in retriever.retrieve("杭州慢行")
