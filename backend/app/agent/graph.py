from __future__ import annotations

import re
from typing import Any

from langchain.agents import create_agent

from app.core.logging import get_logger, log_event
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.rag.retriever import KnowledgeRetriever
from app.agent.tools import (
    build_knowledge_tool,
    estimate_transport_data,
    get_weather_data,
    search_attractions_data,
    travel_tools,
)
from app.schemas.itinerary import AgentResponse, ItineraryDay, ItineraryItem, TravelPlan


logger = get_logger(__name__)


def build_real_agent_tools(retriever: KnowledgeRetriever):
    """Return the tools visible to the real LangGraph Agent, including RAG."""
    return [*travel_tools(), build_knowledge_tool(retriever)]


KNOWN_DESTINATIONS = ["杭州", "成都", "北京", "上海", "西安", "苏州", "厦门", "重庆", "广州", "深圳"]


def build_agent(settings, checkpointer: Any, retriever: KnowledgeRetriever):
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
    if settings.mock_mode or settings.llm_mock_mode or not settings.openai_api_key:
        log_event(logger, "AGENT_BUILD", mode="mock", reason="mock_mode_or_missing_key")
        # Mock agent stores its compact demo state through the same SQLite file.
        # The official SqliteSaver is reserved for the real LangGraph path below.
        if not hasattr(checkpointer, "load"):
            from app.agent.checkpointer import FallbackSqliteCheckpointer

            checkpointer = FallbackSqliteCheckpointer(settings.checkpoint_db_path)
        return MockTravelAgent(checkpointer, retriever)

    try:
        from langchain_openai import ChatOpenAI

        model_kwargs = {"model": settings.model_name, "api_key": settings.openai_api_key, "temperature": 0.2}
        if settings.openai_base_url:
            model_kwargs["base_url"] = settings.openai_base_url
        model = ChatOpenAI(**model_kwargs, extra_body={"enable_thinking":False})
        agent_tools = build_real_agent_tools(retriever)
        agent = create_agent(
            model=model,
            tools=agent_tools,
            system_prompt=SYSTEM_PROMPT,
            response_format=AgentResponse,
            checkpointer=checkpointer,
            name="tripmate_travel_agent",
        )
        log_event(logger, "AGENT_BUILD", mode="real", model=settings.model_name, tools=[tool.name for tool in agent_tools], rag_tool="retrieve_travel_knowledge")
        return agent
    except Exception:
        # The app remains usable in classroom environments where the provider package or credentials are incomplete.
        log_event(logger, "AGENT_BUILD_FALLBACK", reason="real_agent_initialization_failed")
        return MockTravelAgent(checkpointer, retriever)


# 以下皆为 Mock 逻辑
def _extract_profile(text: str, previous: dict[str, Any] | None = None) -> dict[str, Any]:
    profile = dict(previous or {})
    for city in KNOWN_DESTINATIONS:
        if city in text:
            profile["destination"] = city
            break
    destination_match = re.search(r"(?:去|到|前往|目的地是)([\u4e00-\u9fff]{2,8})", text)
    if destination_match and "destination" not in profile:
        profile["destination"] = destination_match.group(1).rstrip("玩旅游旅行")

    days_match = re.search(r"(\d+)\s*[天日]", text)
    if days_match:
        profile["travel_days"] = int(days_match.group(1))
    budget_match = re.search(r"预算(?:是|为|约|大约)?\s*(\d+(?:\.\d+)?)\s*(万|千|元)?", text)
    if budget_match:
        amount = float(budget_match.group(1))
        unit = budget_match.group(2) or "元"
        multiplier = {"万": 10000, "千": 1000, "元": 1}[unit]
        profile["budget"] = int(amount * multiplier)
    for key, keywords in {
        "companions": ["父母", "老人", "孩子", "亲子", "情侣", "朋友"],
        "preference": ["人文", "自然", "美食", "轻松", "拍照", "博物馆", "历史"],
    }.items():
        found = [keyword for keyword in keywords if keyword in text]
        if found:
            profile[key] = "、".join(found)
    origin_match = re.search(r"从([\u4e00-\u9fff]{2,8})(?:出发|去)", text)
    if origin_match:
        profile["origin"] = origin_match.group(1)
    return profile


def _missing_questions(profile: dict[str, Any]) -> list[str]:
    questions = []
    if not profile.get("destination"):
        questions.append("你想去哪个城市或目的地？")
    if not profile.get("travel_days"):
        questions.append("计划在目的地停留几天？")
    if not profile.get("budget"):
        questions.append("这次旅行预计预算是多少？如果还没确定，也可以告诉我大致预算档位。")
    return questions


def _build_plan(profile: dict[str, Any], retriever: KnowledgeRetriever) -> tuple[TravelPlan, list[str]]:
    destination = profile["destination"]
    days = max(1, min(int(profile.get("travel_days", 3)), 10))
    budget = int(profile.get("budget", days * 1000))
    category = profile.get("preference", "综合")
    attractions = search_attractions_data(destination, category)
    weather = get_weather_data(destination, f"未来 {days} 天")
    transport = estimate_transport_data(profile.get("origin", ""), destination, days)
    knowledge = retriever.retrieve(f"{destination} {category} {profile.get('companions', '')}")
    log_event(
        logger,
        "AGENT_PLAN_CONTEXT",
        destination=destination,
        travel_days=days,
        budget=budget,
        preference=category,
        knowledge_chars=len(knowledge),
    )

    itinerary_days: list[ItineraryDay] = []
    for day in range(1, days + 1):
        first = attractions[(day * 2 - 2) % len(attractions)]
        second = attractions[(day * 2 - 1) % len(attractions)]
        items = [
            ItineraryItem(
                time="上午",
                name=first["name"],
                description=first["description"],
                duration="约 2-3 小时",
                estimated_cost=int(first.get("cost", 0)),
            ),
            ItineraryItem(
                time="下午 / 晚上",
                name=second["name"],
                description=second["description"],
                duration="约 2 小时",
                estimated_cost=int(second.get("cost", 0)),
            ),
        ]
        itinerary_days.append(
            ItineraryDay(day=day, title=f"第 {day} 天 · {first['name']} 与周边", items=items, daily_cost=sum(item.estimated_cost for item in items) + 180)
        )

    tips = [
        f"天气参考：{weather['condition']}，气温 {weather['temperature']}。{weather['advice']}。",
        f"交通建议：{transport['recommended']}，跨城交通估算约 {transport['estimated_cost']} 元。",
        "景点开放时间和预约规则可能变化，出发前请通过官方渠道确认。",
    ]
    if knowledge != "暂无匹配的旅行知识。":
        tips.append("行程参考了本地旅行知识库，可根据你的偏好继续调整。")

    plan = TravelPlan(
        destination=destination,
        summary=f"为你安排一份 {destination}{days} 天旅行计划，整体节奏以{profile.get('preference', '舒适')}为主。",
        travel_days=days,
        budget_estimate=max(budget, sum(day.daily_cost for day in itinerary_days) + transport["estimated_cost"]),
        days=itinerary_days,
        tips=tips,
    )
    return plan, ["get_weather", "search_attractions", "estimate_transport", "retrieve_travel_knowledge"]


def _modify_plan(plan: TravelPlan, content: str) -> TravelPlan:
    updated = plan.model_copy(deep=True)
    replacement_name = "城市公园轻松散步" if "轻松" in content else "西湖边慢行路线"
    replacement_description = "减少连续参观安排，保留休息和自由活动时间。"
    if "不要" in content or "换成" in content or "调整" in content:
        for day in updated.days:
            for item in day.items:
                if any(keyword in item.name for keyword in ["博物馆", "故宫", "武侯祠"]) or "博物馆" in content:
                    item.name = replacement_name
                    item.description = replacement_description
                    item.estimated_cost = 0
                    break
    updated.summary = "已根据你的最新要求调整行程，未修改的日期保持不变。"
    updated.tips.insert(0, "这是在原计划基础上的局部调整，如需继续修改可以直接告诉我日期和偏好。")
    return updated


class MockTravelAgent:
    """Deterministic agent for classes, offline demos, and tests."""

    def __init__(self, checkpointer: Any, retriever: KnowledgeRetriever):
        self.checkpointer = checkpointer
        self.retriever = retriever

    def invoke(self, payload: dict[str, Any], config: dict[str, Any]) -> AgentResponse:
        thread_id = str(config.get("configurable", {}).get("thread_id", ""))
        state = self.checkpointer.load(thread_id)
        content = str(payload["messages"][-1]["content"])
        log_event(logger, "MOCK_AGENT_INVOKE", thread_id=thread_id, content=content, history_count=len(state.get("messages", [])))
        state.setdefault("messages", []).append({"role": "user", "content": content})
        profile = _extract_profile(content, state.get("profile"))
        state["profile"] = profile

        if state.get("plan") and any(keyword in content for keyword in ["修改", "调整", "不要", "换成", "轻松"]):
            log_event(logger, "AGENT_DECISION", thread_id=thread_id, decision="modify_existing_plan")
            plan = _modify_plan(TravelPlan.model_validate(state["plan"]), content)
            response = AgentResponse(
                type="itinerary",
                content="我已经根据你的要求调整了行程。",
                plan=plan,
                tool_calls=[],
            )
        else:
            missing = _missing_questions(profile)
            if missing:
                log_event(logger, "AGENT_DECISION", thread_id=thread_id, decision="ask_question", missing=missing)
                response = AgentResponse(type="question", content=missing[0], plan=None, tool_calls=[])
            else:
                plan, calls = _build_plan(profile, self.retriever)
                log_event(logger, "AGENT_DECISION", thread_id=thread_id, decision="build_itinerary", tool_calls=calls)
                response = AgentResponse(
                    type="itinerary",
                    content=f"我已经为你生成了 {plan.destination} 的旅行计划。你可以继续告诉我想调整哪一天。",
                    plan=plan,
                    tool_calls=calls,
                )

        state["plan"] = response.plan.model_dump() if response.plan else state.get("plan")
        state["messages"].append(
            {
                "role": "assistant",
                "content": response.content,
                "response_type": response.type,
                "plan": response.plan.model_dump() if response.plan else None,
            }
        )
        self.checkpointer.save(thread_id, state)
        log_event(logger, "MOCK_AGENT_STATE_SAVED", thread_id=thread_id, response_type=response.type, has_plan=bool(response.plan))
        return response

    def get_state(self, config: dict[str, Any]) -> dict[str, Any]:
        thread_id = str(config.get("configurable", {}).get("thread_id", ""))
        return self.checkpointer.load(thread_id)
    
    
