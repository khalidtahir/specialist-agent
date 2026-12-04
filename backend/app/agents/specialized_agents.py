from .loader import AgentDef
from .tools import WeatherTool, extract_city
from ..services.azure_foundry import AzureFoundryService, LLMResult


class SpecializedAgent:
    def __init__(self, definition: AgentDef, llm: AzureFoundryService):
        self.definition, self.llm = definition, llm

    def _messages(self, query: str, history: list[dict], extra: str = "") -> list[dict]:
        system = self.definition.prompt + (("\n\n" + extra) if extra else "")
        return [{"role": "system", "content": system}, *history, {"role": "user", "content": query}]

    def process(self, query: str, history: list[dict]) -> tuple[LLMResult, list[dict]]:
        return self.llm.complete(self._messages(query, history)), []


class WeatherAgent(SpecializedAgent):
    def __init__(self, definition: AgentDef, llm: AzureFoundryService, tool: WeatherTool | None = None):
        super().__init__(definition, llm)
        self.tool = tool or WeatherTool()

    def process(self, query: str, history: list[dict]) -> tuple[LLMResult, list[dict]]:
        calls: list[dict] = []
        extra = ""
        city = extract_city(query)
        if city:
            try:
                geo = self.tool.geocode_city(city)
                calls.append({"name": "geocode_city", "arguments": {"city": city}, "result": geo})
                w = self.tool.get_current_weather(geo["lat"], geo["lon"])
                calls.append({"name": "get_current_weather",
                              "arguments": {"lat": geo["lat"], "lon": geo["lon"]}, "result": w})
                extra = (f"Live weather for {geo['location']}: temperature {w['temperature_c']} C, "
                         f"feels like {w['feels_like_c']} C, humidity {w['humidity_pct']}%, "
                         f"conditions {w['conditions']}.")
            except Exception as e:  # a tool failure must not break the answer
                calls.append({"name": "geocode_city", "arguments": {"city": city}, "result": {"error": str(e)}})
        else:
            extra = "No city was found in the question; ask the user to name a city for live data."
        return self.llm.complete(self._messages(query, history, extra)), calls
