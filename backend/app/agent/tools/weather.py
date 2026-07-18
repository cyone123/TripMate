from __future__ import annotations

from datetime import date, timedelta

from langchain_core.tools import tool

from app.core.config import settings
from app.core.logging import get_logger, log_event


logger = get_logger(__name__)


WEATHER_DATA = {
    "杭州": {"condition": "多云", "temperature": "19-26℃", "advice": "适合步行，早晚建议带一件薄外套"},
    "成都": {"condition": "小雨转阴", "temperature": "16-23℃", "advice": "建议携带折叠伞，室外路线预留机动时间"},
    "北京": {"condition": "晴", "temperature": "18-29℃", "advice": "紫外线较强，建议做好防晒并安排适量休息"},
    "上海": {"condition": "晴间多云", "temperature": "20-27℃", "advice": "适合城市漫步，热门景点建议错峰"},
    "西安": {"condition": "晴", "temperature": "17-28℃", "advice": "昼夜温差较大，建议分层穿衣"},
}


def get_weather_data(destination: str, date_range: str = "未来 3 天") -> dict:
    log_event(logger, "TOOL_CALL", tool="get_weather", destination=destination, date_range=date_range, mode="mock" if settings.mock_mode else "remote")
    if not settings.mock_mode and settings.weather_api_url:
        try:
            import httpx

            response = httpx.get(
                settings.weather_api_url,
                params={"destination": destination, "date_range": date_range},
                headers={"Authorization": f"Bearer {settings.travel_api_key}"} if settings.travel_api_key else {},
                timeout=8,
            )
            response.raise_for_status()
            remote = response.json()
            if isinstance(remote, dict):
                result = {**remote, "destination": destination, "date_range": date_range, "source": "remote"}
                log_event(logger, "TOOL_RESULT", tool="get_weather", source="remote", result=result)
                return result
        except Exception as error:
            # Remote services are optional; the local dataset keeps class demos reliable.
            log_event(logger, "TOOL_REMOTE_FALLBACK", tool="get_weather", error=error)
    default = {"condition": "晴间多云", "temperature": "18-26℃", "advice": "建议关注出发前天气预报"}
    payload = WEATHER_DATA.get(destination, default).copy()
    payload.update({"destination": destination, "date_range": date_range})
    log_event(logger, "TOOL_RESULT", tool="get_weather", source="local", result=payload)
    return payload


@tool
def get_weather(destination: str, date_range: str = "未来 3 天") -> dict:
    # 任务 2 的工具扩展提示：如果接入真实天气 API，仍需保持统一返回字段，
    # 并在远程服务失败时保留本地 Mock 回退。
    """查询旅行目的地在指定日期范围内的天气和出行建议。"""
    return get_weather_data(destination, date_range)
