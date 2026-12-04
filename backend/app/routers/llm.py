from functools import lru_cache

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..agents.orchestrator import Orchestrator
from ..services.azure_foundry import AzureFoundryService

router = APIRouter(prefix="/api/llm", tags=["llm"])


class Message(BaseModel):
    role: str
    content: str


class QueryRequest(BaseModel):
    query: str = Field(min_length=1)
    conversation_history: list[Message] | None = None


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1)


class ChatRequest(BaseModel):
    messages: list[Message]


@lru_cache
def get_orchestrator() -> Orchestrator:
    return Orchestrator()


@router.post("/chatbot/query")
def chatbot_query(req: QueryRequest):
    history = [m.model_dump() for m in (req.conversation_history or [])]
    return get_orchestrator().run(req.query, history)


@router.get("/chatbot/agents")
def chatbot_agents():
    return {"agents": get_orchestrator().roster()}


def _direct(messages: list[dict]) -> dict:
    """Direct LLM endpoints: no system prompt, no routing."""
    try:
        r = AzureFoundryService().complete(messages)
        return {"response": r.text, "error": None}
    except Exception as e:
        return {"response": "", "error": str(e)}


@router.post("/generate")
def generate(req: GenerateRequest):
    return _direct([{"role": "user", "content": req.prompt}])


@router.post("/chat")
def chat(req: ChatRequest):
    return _direct([m.model_dump() for m in req.messages])
