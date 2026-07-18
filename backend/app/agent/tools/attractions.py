from __future__ import annotations

from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


ATTRACTIONS = {
    "杭州": [
        {"name": "西湖", "category": "自然与人文", "description": "适合慢行、骑行和观景的经典城市名片", "cost": 0},
        {"name": "灵隐寺", "category": "人文", "description": "山林环境清幽，适合安排半天参观", "cost": 75},
        {"name": "中国茶叶博物馆", "category": "人文", "description": "了解茶文化与江南园林的轻松路线", "cost": 10},
        {"name": "河坊街", "category": "美食与人文", "description": "适合傍晚散步和品尝地方小吃", "cost": 0},
        {"name": "西溪湿地", "category": "自然", "description": "适合安排半天的自然景观体验", "cost": 80},
    ],
    "成都": [
        {"name": "宽窄巷子", "category": "人文与美食", "description": "老成都街巷体验，适合慢慢闲逛", "cost": 0},
        {"name": "大熊猫繁育研究基地", "category": "亲子与自然", "description": "建议上午前往，避开人流高峰", "cost": 55},
        {"name": "武侯祠", "category": "人文", "description": "三国文化主题景点，适合历史爱好者", "cost": 50},
        {"name": "锦里", "category": "美食与人文", "description": "傍晚适合逛街和体验地方小吃", "cost": 0},
    ],
    "北京": [
        {"name": "故宫博物院", "category": "人文", "description": "经典历史文化路线，需要提前预约", "cost": 60},
        {"name": "颐和园", "category": "自然与人文", "description": "园林与湖景结合，建议预留半天", "cost": 30},
        {"name": "什刹海", "category": "休闲", "description": "适合傍晚散步和体验胡同风貌", "cost": 0},
    ],
}


def search_attractions_data(destination: str, category: str = "综合", duration: str = "半天") -> list[dict]:
    log_event(logger, "TOOL_CALL", tool="search_attractions", destination=destination, category=category, duration=duration, mode="mock" if settings.mock_mode else "remote")
    if not settings.mock_mode and settings.attractions_api_url:
        try:
            import httpx

            response = httpx.get(
                settings.attractions_api_url,
                params={"destination": destination, "category": category, "duration": duration},
                headers={"Authorization": f"Bearer {settings.travel_api_key}"} if settings.travel_api_key else {},
                timeout=8,
            )
            response.raise_for_status()
            remote = response.json()
            if isinstance(remote, list):
                log_event(logger, "TOOL_RESULT", tool="search_attractions", source="remote", result_count=len(remote), result=remote)
                return remote
        except Exception as error:
            log_event(logger, "TOOL_REMOTE_FALLBACK", tool="search_attractions", error=error)
    items = ATTRACTIONS.get(destination, [
        {"name": f"{destination}城市中心", "category": "综合", "description": "适合初次到访的城市探索路线", "cost": 0},
        {"name": f"{destination}当地文化街区", "category": "人文与美食", "description": "适合感受当地生活和品尝特色美食", "cost": 0},
        {"name": f"{destination}城市公园", "category": "自然", "description": "适合安排轻松的半日散步", "cost": 0},
    ])
    if category in {"综合", "", "不限"}:
        log_event(logger, "TOOL_RESULT", tool="search_attractions", source="local", result_count=len(items), result=items)
        return items
    filtered = [item for item in items if category in item["category"] or item["category"] in category]
    result = filtered or items
    log_event(logger, "TOOL_RESULT", tool="search_attractions", source="local", result_count=len(result), result=result)
    return result


@tool
def search_attractions(destination: str, category: str = "综合", duration: str = "半天") -> list[dict]:
    """查询目的地适合用户偏好的景点和活动。"""
    return search_attractions_data(destination, category, duration)
