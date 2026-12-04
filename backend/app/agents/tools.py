"""WeatherTool: Nominatim geocoding + Open-Meteo current weather (both read-only)."""
import re
import httpx

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OPEN_METEO = "https://api.open-meteo.com/v1/forecast"
UA = {"User-Agent": "multi-agent-app/1.0"}

WMO = {0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast", 45: "fog", 48: "rime fog",
       51: "light drizzle", 53: "drizzle", 55: "dense drizzle", 61: "light rain", 63: "rain", 65: "heavy rain",
       71: "light snow", 73: "snow", 75: "heavy snow", 80: "rain showers", 81: "rain showers", 82: "violent showers",
       95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with heavy hail"}


def extract_city(query: str) -> str | None:
    """Heuristic city extraction from a weather query."""
    m = re.search(r"\b(?:in|at|for|near|of)\s+([A-Z][\w'\-]*(?:\s+[A-Z][\w'\-]*)*)", query)
    if m:
        return m.group(1).strip()
    m = re.search(r"\b(?:in|at|for|near|of)\s+([a-zA-Z][\w'\-]*(?:\s+[a-zA-Z][\w'\-]*)?)\s*[?.!]*$", query)
    return m.group(1).strip() if m else None


class WeatherTool:
    TOOL_DEFS = [
        {"name": "geocode_city", "description": "Resolve a city name to coordinates via Nominatim (OpenStreetMap)", "type": "read"},
        {"name": "get_current_weather", "description": "Fetch current weather for coordinates via Open-Meteo", "type": "read"},
    ]

    def __init__(self, http: httpx.Client | None = None):
        self.http = http or httpx.Client(timeout=10.0, headers=UA)

    def geocode_city(self, city: str) -> dict:
        r = self.http.get(NOMINATIM, params={"q": city, "format": "json", "limit": 1})
        r.raise_for_status()
        data = r.json()
        if not data:
            raise ValueError(f"Could not find location '{city}'")
        d = data[0]
        return {"lat": float(d["lat"]), "lon": float(d["lon"]), "location": d.get("display_name", city)}

    def get_current_weather(self, lat: float, lon: float) -> dict:
        r = self.http.get(OPEN_METEO, params={
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code"})
        r.raise_for_status()
        c = r.json()["current"]
        return {"temperature_c": c["temperature_2m"], "feels_like_c": c["apparent_temperature"],
                "humidity_pct": c["relative_humidity_2m"],
                "conditions": WMO.get(c["weather_code"], f"code {c['weather_code']}")}
