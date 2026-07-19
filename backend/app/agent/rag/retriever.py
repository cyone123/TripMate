from __future__ import annotations

from pathlib import Path

from app.core.logging import get_logger, log_event
from app.core.config import settings as default_settings
from app.agent.rag.vector_store import ChromaKnowledgeStore


logger = get_logger(__name__)


# STUDENT TODO 5：理解和验证 RAG
#
# 任务目标：理解 Markdown 文档如何进入 Chroma，以及用户问题如何召回相关上下文。
#
# 请完成以下任务：
# 1. 在 backend/data/knowledge/ 中补充或修改一个目的地知识；
# 2. 阅读 documents.py、vector_store.py 和本文件的调用关系；
# 3. 调整 top_k 或查询文本，观察召回内容变化；
# 4. 让新增知识实际影响一次旅行建议；
# 5. 在 tests/test_rag.py 中保留一个可重复的检索断言。
#
# 验收方式：查看后端日志中的 RAG_SEARCH 和 RAG_RETRIEVE_CONTEXT 事件。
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
