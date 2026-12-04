"""Linear LangGraph: route -> execute -> END."""
import uuid
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from .loader import load_agents, AgentDef
from .specialized_agents import SpecializedAgent, WeatherAgent
from ..services.azure_foundry import AzureFoundryService

OUT_OF_SCOPE = ("Sorry, I can only help with these topics: {topics}. "
                "Please ask a question related to one of them.")


class State(TypedDict, total=False):
    query: str
    history: list
    selected_agent: str | None
    response: str
    error: str | None
    tool_calls: list
    model_calls: list


class Orchestrator:
    def __init__(self, llm: AzureFoundryService | None = None, agents: dict[str, AgentDef] | None = None,
                 weather_tool=None):
        self.llm = llm or AzureFoundryService()
        self.defs = agents if agents is not None else load_agents()
        self.weather_tool = weather_tool
        self.graph = self._build()

    @property
    def enabled(self) -> dict[str, AgentDef]:
        return {n: a for n, a in self.defs.items() if a.enabled}

    def roster(self) -> list[dict]:
        return [{"name": a.name, "description": a.description, "enabled": a.enabled,
                 "keywords": a.keywords, "skills": a.skills} for a in self.defs.values()]

    @staticmethod
    def _record(state: State, phase: str, agent: str | None, r) -> None:
        state.setdefault("model_calls", []).append({
            "phase": phase, "agent": agent, "requested_deployment": r.requested_deployment,
            "configured_model": r.configured_model, "reported_model": r.reported_model,
            "completion_id": r.completion_id, "prompt_tokens": r.prompt_tokens,
            "completion_tokens": r.completion_tokens, "total_tokens": r.total_tokens,
            "finish_reason": r.finish_reason})

    def _route_query(self, state: State) -> State:
        enabled = self.enabled
        listing = "\n".join(f"- {n}: {a.description}" for n, a in enabled.items())
        prompt = (f"You are a router. Choose the single best agent for the user query.\n"
                  f"Agents:\n{listing}\n\nQuery: {state['query']}\n\n"
                  f"Reply with ONLY the exact agent name, or `none` if no agent fits.")
        try:
            r = self.llm.complete([{"role": "user", "content": prompt}], temperature=0, max_tokens=20)
            self._record(state, "routing", None, r)
            choice = r.text.strip().strip("`'\" .")
            state["selected_agent"] = choice if choice in enabled else None
        except Exception as e:
            state["selected_agent"] = None
            state["error"] = f"Routing failed: {e}"
        return state

    def _execute_agent(self, state: State) -> State:
        if state.get("error"):
            state["response"] = ""
            return state
        name = state.get("selected_agent")
        if not name:
            topics = ", ".join(a.description for a in self.enabled.values())
            state["response"] = OUT_OF_SCOPE.format(topics=topics)
            return state
        d = self.defs[name]
        agent = (WeatherAgent(d, self.llm, self.weather_tool) if name == "weather_expert"
                 else SpecializedAgent(d, self.llm))
        try:
            r, calls = agent.process(state["query"], state.get("history", []))
            state["response"] = r.text
            state["tool_calls"] = calls
            self._record(state, "specialist", name, r)
        except Exception as e:
            state["response"] = ""
            state["error"] = f"Agent '{name}' failed: {e}"
        return state

    def _build(self):
        g = StateGraph(State)
        g.add_node("route", self._route_query)
        g.add_node("execute", self._execute_agent)
        g.set_entry_point("route")
        g.add_edge("route", "execute")
        g.add_edge("execute", END)
        return g.compile()

    def run(self, query: str, history: list[dict] | None = None) -> dict[str, Any]:
        out = self.graph.invoke({"query": query, "history": history or [], "tool_calls": [], "model_calls": []})
        calls = out.get("tool_calls", [])
        return {
            "response": out.get("response", ""), "error": out.get("error"),
            "agent": out.get("selected_agent"),
            "request_id": str(uuid.uuid4()),
            "routing_trace": {"selected_agent": out.get("selected_agent")},
            "tool_calls": {"calls": calls, "tool_names": [c["name"] for c in calls]},
            "model_calls": out.get("model_calls", []),
        }
