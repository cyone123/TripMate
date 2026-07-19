from app.agent.tools import estimate_transport_data, get_weather_data, search_attractions_data


class StubResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_travel_tools_call_configured_services(monkeypatch):
    monkeypatch.setattr("app.agent.tools.weather.settings.travel_api_key", "test-key")
    monkeypatch.setattr("app.agent.tools.weather.settings.weather_api_url", "https://weather.example/v3/weather/weatherInfo")
    monkeypatch.setattr("app.agent.tools.weather.settings.attractions_api_url", "https://weather.example/v5/place/text")
    monkeypatch.setattr("app.agent.tools.weather.settings.transport_api_url", "https://weather.example/v5/direction/driving")

    def stub_get(url, **kwargs):
        if url.endswith("weatherInfo"):
            return StubResponse({"status": "1", "forecasts": [{"city": "杭州", "adcode": "330100", "casts": []}]})
        if url.endswith("place/text"):
            return StubResponse({"status": "1", "pois": [{"name": "西湖"}]})
        if url.endswith("geocode/geo"):
            return StubResponse({"status": "1", "geocodes": [{"location": "120.1,30.2"}]})
        return StubResponse({"status": "1", "route": {"paths": [{"distance": "1000", "duration": "60", "cost": {"tolls": "0"}}]}})

    monkeypatch.setattr("httpx.get", stub_get)

    assert get_weather_data("杭州")["destination"] == "杭州"
    assert search_attractions_data("杭州")
    assert estimate_transport_data("上海", "杭州", 3)["distance_m"] == "1000"


def test_travel_tools_normalize_amap_responses(monkeypatch):
    monkeypatch.setattr("app.agent.tools.weather.settings.travel_api_key", "test-key")
    monkeypatch.setattr("app.agent.tools.weather.settings.weather_api_url", "https://restapi.amap.test/v3/weather/weatherInfo")
    monkeypatch.setattr("app.agent.tools.weather.settings.attractions_api_url", "https://restapi.amap.test/v5/place/text")
    monkeypatch.setattr("app.agent.tools.weather.settings.transport_api_url", "https://restapi.amap.test/v5/direction/driving")

    calls = []

    def stub_get(url, **kwargs):
        calls.append((url, kwargs["params"]))
        if url.endswith("/v3/weather/weatherInfo"):
            return StubResponse(
                {
                    "status": "1",
                    "forecasts": [
                        {
                            "adcode": "330100",
                            "casts": [{"date": "2026-07-20", "dayweather": "晴"}],
                        }
                    ],
                }
            )
        if url.endswith("/v5/place/text"):
            return StubResponse(
                {
                    "status": "1",
                    "pois": [
                        {
                            "name": "西湖风景名胜区",
                            "address": "龙井路1号",
                            "type": "风景名胜",
                            "location": "120.1,30.2",
                            "tel": "",
                        }
                    ],
                }
            )
        if url.endswith("/v3/geocode/geo"):
            location = "121.4,31.2" if kwargs["params"]["address"] == "上海" else "120.1,30.2"
            return StubResponse({"status": "1", "geocodes": [{"location": location}]})
        return StubResponse(
            {
                "status": "1",
                "route": {
                    "paths": [
                        {"distance": "180000", "duration": "9000", "cost": {"tolls": "75"}}
                    ]
                },
            }
        )

    monkeypatch.setattr("httpx.get", stub_get)

    weather = get_weather_data("杭州")
    attractions = search_attractions_data("杭州", "博物馆")
    transport = estimate_transport_data("上海", "杭州", 3)

    assert weather["source"] == "amap"
    assert weather["forecasts"][0]["dayweather"] == "晴"
    assert attractions[0]["name"] == "西湖风景名胜区"
    assert transport["distance_m"] == "180000"
    assert transport["tolls"] == "75"
    assert calls[0][1]["extensions"] == "all"
    assert calls[1][1]["keywords"] == "博物馆"
    assert calls[-1][1]["origin"] == "121.4,31.2"
