import asyncio
from datetime import date
from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app import agent
from backend.app.models import TravelerProfile
from backend.app.main import app

client = TestClient(app)


def test_health_reports_configured_local_model(monkeypatch):
    monkeypatch.setenv("TRAVEL_AGENT_MODEL_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5-coder:7b")

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["model_provider"] == "ollama"
    assert response.json()["model"] == "qwen2.5-coder:7b"


def test_plan_trip_includes_visa_caveat_without_claiming_live_booking(
    monkeypatch,
):
    async def fake_itinerary(_trip, _profile):
        return "Day 1: Explore the old town."

    monkeypatch.setattr("backend.app.main.create_itinerary", fake_itinerary)
    response = client.post(
        "/api/plan",
        json={
            "origin": "Toronto",
            "destination": "Lisbon",
            "start_date": date(2027, 5, 1).isoformat(),
            "end_date": date(2027, 5, 3).isoformat(),
            "travelers": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["booking_integrations_connected"] is False
    assert any("does not determine eligibility" in item for item in response.json()["visa_guidance"])


def test_trip_rejects_end_date_before_start_date():
    response = client.post(
        "/api/plan",
        json={
            "origin": "Toronto",
            "destination": "Lisbon",
            "start_date": "2027-05-04",
            "end_date": "2027-05-03",
            "travelers": 1,
        },
    )

    assert response.status_code == 422


def test_langgraph_planner_returns_model_itinerary(monkeypatch):
    class FakeModel:
        async def ainvoke(self, _messages):
            return SimpleNamespace(content="Day 1: Visit the local market.")

    monkeypatch.setattr(agent, "_chat_model", lambda: FakeModel())
    trip = agent.TripRequest(
        origin="Toronto",
        destination="Lisbon",
        start_date=date(2027, 5, 1),
        end_date=date(2027, 5, 3),
    )

    itinerary = asyncio.run(
        agent.create_itinerary(
            trip, TravelerProfile(travel_style="Slow mornings")
        )
    )

    assert itinerary == "Day 1: Visit the local market."
