from app.agent.tools.attractions import search_attractions, search_attractions_data
from app.agent.tools.knowledge import build_knowledge_tool
from app.agent.tools.transport import estimate_transport, estimate_transport_data
from app.agent.tools.weather import get_weather, get_weather_data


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
