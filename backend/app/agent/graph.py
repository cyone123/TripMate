from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy
from langchain_openai import ChatOpenAI

from app.core.logging import get_logger, log_event
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.rag.retriever import KnowledgeRetriever
from app.agent.tools import (
    build_knowledge_tool,
    travel_tools,
)
from app.schemas.itinerary import AgentResponse


logger = get_logger(__name__)


def build_real_agent_tools(retriever: KnowledgeRetriever, travel_tool_list=None):
    """Return the tools visible to the real LangGraph Agent, including RAG."""
    return [*(travel_tool_list if travel_tool_list is not None else travel_tools()), build_knowledge_tool(retriever)]


def build_agent(settings, checkpointer: Any, retriever: KnowledgeRetriever, travel_tool_list=None):
    # STUDENT TODO 3 (必做)：完成 Agent Graph 配置
    #
    # 任务目标：理解模型、系统提示词、工具和 Checkpointer 如何组合成一个 Agent。
    #
    # 请完成或验证以下内容：
    # 1. 找到模型、SYSTEM_PROMPT、travel_tools() 和 checkpointer 的接入位置；
    # 2. 尝试注册一个新增工具，或增加一个明确的预算/体力约束；
    # 3. 保留 checkpointer=checkpointer；
    # 4. 保证每次请求继续使用 API 层传入的 session_id 对应的 thread_id，不能写死。
    #
    # 验收方式：创建两个会话，分别规划不同目的地，验证两边的记忆不会串线。
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY must be configured for the travel agent")

    model_kwargs = {"model": settings.model_name, "api_key": settings.openai_api_key}
    if settings.openai_base_url:
        model_kwargs["base_url"] = settings.openai_base_url
    model = ChatOpenAI(**model_kwargs)
    agent_tools = build_real_agent_tools(retriever, travel_tool_list)
    agent = create_agent(
        model=model,
        tools=agent_tools,
        system_prompt=SYSTEM_PROMPT,
        response_format=ToolStrategy(   
            AgentResponse,
            handle_errors=(
                "AgentResponse 结构不合法。"
                "plan 必须是 JSON 对象或 null，不能是序列化后的 JSON 字符串。请修正后重新调用。"
            ),
        ),
        checkpointer=checkpointer,
        name="tripmate_travel_agent",
    )
    log_event(logger, "AGENT_BUILD", model=settings.model_name, tools=[tool.name for tool in agent_tools], rag_tool="retrieve_travel_knowledge")
    return agent
    
    
