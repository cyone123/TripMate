import pytest

from tripmate_qt.domain.models import HistoryMessage, PayloadError, Session, TravelPlan


def test_parses_complete_travel_plan():
    plan = TravelPlan.from_json({
        "destination": "杭州",
        "summary": "西湖与美食三日游",
        "travel_days": 3,
        "budget_estimate": 2200,
        "days": [{
            "day": 1, "title": "西湖", "daily_cost": 300,
            "items": [{"time": "09:00", "name": "断桥", "description": "湖边漫步", "duration": "2 小时", "estimated_cost": 0}],
        }],
        "tips": ["提前预约热门景点"],
    })

    assert plan.destination == "杭州"
    assert plan.days[0].items[0].name == "断桥"
    assert plan.days[0].items[0].estimated_cost == 0


def test_parsers_reject_required_invalid_fields(sample_session_payload):
    sample_session_payload["id"] = "not-an-int"

    with pytest.raises(PayloadError):
        Session.from_json(sample_session_payload)

    with pytest.raises(PayloadError):
        HistoryMessage.from_json({"id": "m1", "role": "assistant", "content": "ok", "response_type": "unknown"})
