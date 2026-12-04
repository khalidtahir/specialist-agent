from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.agents.loader import load_agents
from app.agents.orchestrator import Orchestrator
from app.agents.tools import extract_city
from app.services.azure_foundry import AzureFoundryService


class FakeClient:
    """Fake OpenAI client: routing call returns `route`, specialist call returns an echo."""

    def __init__(self, route):
        self.route = route
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        is_router = kw["messages"][0]["content"].startswith("You are a router")
        text = self.route if is_router else "answer: " + kw["messages"][-1]["content"]
        return SimpleNamespace(
            id="cmpl-1", model="fake", choices=[SimpleNamespace(message=SimpleNamespace(content=text), finish_reason="stop")],
            usage=SimpleNamespace(prompt_tokens=1, completion_tokens=2, total_tokens=3))


class FakeWeather:
    def geocode_city(self, city):
        return {"lat": 1.0, "lon": 2.0, "location": city}

    def get_current_weather(self, lat, lon):
        return {"temperature_c": 20, "feels_like_c": 19, "humidity_pct": 50, "conditions": "clear sky"}


def make(route):
    fc = FakeClient(route)
    return Orchestrator(llm=AzureFoundryService(client=fc), weather_tool=FakeWeather()), fc


def test_roster_parsed():
    a = load_agents()
    assert set(a) == {"capitals_expert", "arithmetic_expert", "sports_expert", "weather_expert", "history_expert"}
    assert a["capitals_expert"].skills


def test_route_to_specialist():
    o, _ = make("capitals_expert")
    r = o.run("Capital of France?")
    assert r["agent"] == "capitals_expert" and r["response"].startswith("answer:")
    assert r["routing_trace"]["selected_agent"] == "capitals_expert"
    assert [m["phase"] for m in r["model_calls"]] == ["routing", "specialist"]


def test_none_gives_fallback():
    o, _ = make("none")
    r = o.run("Tell me a joke")
    assert r["agent"] is None and "Sorry" in r["response"] and r["error"] is None


def test_invalid_agent_name_is_fallback():
    o, _ = make("made_up_agent")
    assert o.run("x")["agent"] is None


def test_history_goes_to_specialist_only():
    o, fc = make("sports_expert")
    o.run("Who won?", [{"role": "user", "content": "earlier"}])
    router_call, spec_call = fc.calls
    assert all(m["content"] != "earlier" for m in router_call["messages"])
    assert any(m["content"] == "earlier" for m in spec_call["messages"])


def test_weather_tools():
    o, _ = make("weather_expert")
    r = o.run("What is the weather in Paris?")
    assert r["tool_calls"]["tool_names"] == ["geocode_city", "get_current_weather"]


def test_extract_city():
    assert extract_city("What's the weather in New York?") == "New York"
    assert extract_city("is it raining") is None


def test_error_returned_with_200():
    class Boom:
        chat = SimpleNamespace(completions=SimpleNamespace(create=lambda **k: (_ for _ in ()).throw(RuntimeError("down"))))
    o = Orchestrator(llm=AzureFoundryService(client=Boom()))
    r = o.run("hi")
    assert "Routing failed" in r["error"]


def test_api(monkeypatch):
    from app.main import app
    from app.routers import llm
    o, _ = make("arithmetic_expert")
    monkeypatch.setattr(llm, "get_orchestrator", lambda: o)
    c = TestClient(app)
    assert len(c.get("/api/llm/chatbot/agents").json()["agents"]) == 5
    r = c.post("/api/llm/chatbot/query", json={"query": "2+2", "conversation_history": [{"role": "user", "content": "a"}]})
    assert r.status_code == 200 and r.json()["agent"] == "arithmetic_expert"
    assert c.post("/api/llm/chatbot/query", json={"query": ""}).status_code == 422
