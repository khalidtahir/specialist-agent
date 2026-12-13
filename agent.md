# Inquiry Resolution Agent

## Agent Names
- `inquiry-resolution-agent` (the application; routes to the specialists below)
- `capitals_expert`
- `arithmetic_expert`
- `sports_expert`
- `weather_expert`
- `history_expert`

## Purpose
Answer a user's question by routing it to the single best specialist agent. A router LLM call picks the specialist from the agents' descriptions; the specialist then answers using its own system prompt. The weather specialist also fetches live current weather for the city named in the question. If no specialist fits, the agent returns a fixed out-of-scope message.

## Intended Users
General users who want quick answers on world capitals and geography, arithmetic, sports, weather and climate, and world history. No login or special role is needed.

## Inputs and Outputs
**Endpoint:** `POST /api/llm/chatbot/query` (also `GET /api/llm/chatbot/agents` for the agent list)

**Input**
- `query` (string, required): the user's question.
- `conversation_history` (optional list of `{role, content}`): earlier turns, passed to the specialist only.

**Output**
- `response`: the answer text.
- `error`: an error message if routing or the specialist failed (the HTTP status is still 200).
- `agent`: the selected specialist, or `null` if none fit.
- `request_id` and `routing_trace.selected_agent`.
- `tool_calls`: each tool call with its name, arguments and result, plus `tool_names`.
- `model_calls`: per LLM call, the phase, agent, requested deployment, configured and reported model, completion id, token counts and finish reason.

## Data and Access
- **LLM:** Azure Foundry through the OpenAI-compatible `/openai/v1/` endpoint (API key from environment variables).
- **Nominatim (OpenStreetMap):** read-only city geocoding.
- **Open-Meteo:** read-only current weather.
- No database, no file access, and no write actions. Conversation history is supplied by the caller and nothing is stored between requests.
- The endpoint requires no authentication.

## Limitations
- Handles one question at a time with one specialist; there is no hand-off between specialists and no memory between requests.
- Only the five listed topics are supported; anything else gets the out-of-scope message.
- Weather needs a city name in the question. The city is extracted heuristically, so unusual phrasing or ambiguous place names may resolve to the wrong place or fail.
- Weather covers current conditions only, not forecasts.
- Answers come from an LLM and can be wrong; they are not verified.
- Failures are returned in the `error` field rather than as an HTTP error status.

## Example Prompts
- **capitals_expert:** "What is the capital of Australia?"
- **arithmetic_expert:** "What is 15% of 240? Show the steps."
- **sports_expert:** "How many players are on the court for each basketball team?"
- **weather_expert:** "What is the weather in Toronto right now?"
- **history_expert:** "What caused the fall of the Western Roman Empire?"
- **Out of scope:** "Write me a poem about cats." (returns the fallback message)
