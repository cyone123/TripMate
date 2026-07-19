from app.agent.tools import estimate_transport_data, get_weather_data, search_attractions_data


class StubResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_travel_tools_call_configured_services(monkeypatch):
    monkeypatch.setattr("app.agent.tools.weather.settings.weather_api_url", "https://weather.example")
    monkeypatch.setattr("app.agent.tools.attractions.settings.attractions_api_url", "https://attractions.example")
    monkeypatch.setattr("app.agent.tools.transport.settings.transport_api_url", "https://transport.example")
    responses = {
        "https://weather.example": {"condition": "晴", "temperature": "20-28℃", "advice": "适合步行"},
        "https://attractions.example": [{"name": "西湖", "description": "湖畔慢行", "cost": 0}],
        "https://transport.example": {"recommended": "高铁", "estimated_cost": 420},
    }

    def stub_get(url, **kwargs):
        return StubResponse(responses[url])

    monkeypatch.setattr("httpx.get", stub_get)

    assert get_weather_data("杭州")["destination"] == "杭州"
    assert search_attractions_data("杭州")
    assert estimate_transport_data("上海", "杭州", 3)["estimated_cost"] > 0
