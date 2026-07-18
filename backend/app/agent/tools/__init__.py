from app.agent.tools.attractions import search_attractions, search_attractions_data
from app.agent.tools.knowledge import build_knowledge_tool
from app.agent.tools.transport import estimate_transport, estimate_transport_data
from app.agent.tools.weather import get_weather, get_weather_data


# STUDENT TODO 2 (必做) ：理解并扩展旅行工具
#
# 任务目标：掌握 LangChain Tool 的输入、输出和注册方式。
#
# 基础要求：
# 1. 阅读 weather、attractions、transport 三个工具；
# 2. 至少修改一个工具的返回字段、筛选规则或 Mock 数据；
# 3. 保证工具返回结构稳定，并为修改补充一个测试；
# 4. 确保 Agent 最终仍能调用至少两个工具。
#
# 进阶：新增 search_restaurants 或类似工具，并同时修改 Prompt、工具注册和测试。
def travel_tools():
    return [get_weather, search_attractions, estimate_transport]


__all__ = [
    "get_weather",
    "get_weather_data",
    "search_attractions",
    "search_attractions_data",
    "estimate_transport",
    "estimate_transport_data",
    "build_knowledge_tool",
    "travel_tools",
]
