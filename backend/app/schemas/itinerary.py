from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ItineraryItem(BaseModel):
    time: str
    name: str
    description: str
    duration: str = "约 2 小时"
    estimated_cost: int = 0


class ItineraryDay(BaseModel):
    day: int
    title: str
    items: list[ItineraryItem] = Field(default_factory=list)
    daily_cost: int = 0


# STUDENT TODO 4：完善结构化 TravelPlan
#
# 任务目标：理解 Pydantic 嵌套模型如何把 Agent 输出变成前端可以稳定渲染的数据。
#
# 请完成以下任务：
# 1. 阅读 TravelPlan、ItineraryDay、ItineraryItem 的字段和校验；
# 2. 为至少一个字段增加合理的约束，或增加 weather_note、transport_note 等字段；
# 3. 同步检查 Agent Prompt 和 Vue 行程组件；
# 4. 为新增字段补充一个解析或接口测试。
#
# 注意：不能只改这里。任何新增字段都必须完成“后端生成 -> API 返回 -> 前端展示”的完整链路。
class TravelPlan(BaseModel):
    destination: str
    summary: str
    travel_days: int = Field(ge=1, le=30)
    budget_estimate: int = Field(default=0, ge=0)
    days: list[ItineraryDay] = Field(default_factory=list)
    tips: list[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    type: Literal["text", "question", "itinerary"]
    content: str = Field(description="消息正文，生成最终行程时，正文仅作简单总结")
    plan: TravelPlan | None = None
    tool_calls: list[str] = Field(default_factory=list)

    @field_validator("plan", mode="before")
    @classmethod
    def parse_stringified_plan(cls, value: object) -> object:
        """Accept OpenAI-compatible models that stringify nested tool arguments."""
        if not isinstance(value, str):
            return value
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
