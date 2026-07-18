from app.agent.tools import estimate_transport_data, get_weather_data, search_attractions_data


def test_travel_tools_have_stable_shapes():
    assert get_weather_data("杭州")["destination"] == "杭州"
    assert search_attractions_data("杭州")
    assert estimate_transport_data("上海", "杭州", 3)["estimated_cost"] > 0
