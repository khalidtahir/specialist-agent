# Inquiry Resolution Agent

FastAPI + LangGraph service that routes a question to one specialist agent
(`capitals_expert`, `arithmetic_expert`, `sports_expert`, `weather_expert`, `history_expert`)
using an Azure Foundry LLM through the OpenAI client. Includes a small chat UI at `/`.

## Run

```powershell
cd apps/multi-agent
copy .env.example .env        # fill in AZURE_FOUNDRY_ENDPOINT / _API_KEY / _DEPLOYMENT / _MODEL
python -m venv <short-path>\venv   # use a SHORT path on Windows (long paths break xxhash)
<short-path>\venv\Scripts\python -m pip install -r backend/requirements.txt
cd backend
<short-path>\venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000. Tests: `python -m pytest` in `backend/` (LLM and weather mocked).

## API (no authentication)
- `POST /api/llm/chatbot/query` `{"query", "conversation_history": [{"role","content"}]}` ->
  `{response, error, agent, request_id, routing_trace, tool_calls{calls,tool_names}, model_calls[]}`
- `GET /api/llm/chatbot/agents` effective parsed roster
- `POST /api/llm/generate`, `POST /api/llm/chat` direct LLM calls, no system prompt
- `GET /health`

## Layout
- `backend/app/agents/agents.md` agent roster + prompts; `skills.md` descriptive metadata
- `backend/app/agents/orchestrator.py` route -> execute -> END graph; `specialized_agents.py`; `tools.py`
- `backend/app/services/azure_foundry.py` LLM client; `config.py` env vars
- `docs/MA_deployed.yml` manifest (owner/category/apmCode/version/URL left blank for the owner)
