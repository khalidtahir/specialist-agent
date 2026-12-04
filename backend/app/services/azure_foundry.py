"""Azure Foundry LLM client (OpenAI-compatible /openai/v1/ endpoint)."""
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from ..config import get_settings


@dataclass
class LLMResult:
    text: str
    requested_deployment: str
    configured_model: str
    reported_model: str | None = None
    completion_id: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    finish_reason: str | None = None


class AzureFoundryService:
    def __init__(self, client: Any = None):
        self.settings = get_settings()
        self._client = client

    @property
    def client(self) -> Any:
        if self._client is None:
            s = self.settings
            if not s.endpoint or not s.api_key:
                raise RuntimeError("AZURE_FOUNDRY_ENDPOINT and AZURE_FOUNDRY_API_KEY must be set")
            self._client = OpenAI(base_url=f"{s.endpoint}/openai/v1/", api_key=s.api_key)
        return self._client

    def complete(self, messages: list[dict], temperature: float = 0.2, max_tokens: int = 800) -> LLMResult:
        s = self.settings
        resp = self.client.chat.completions.create(
            model=s.deployment, messages=messages, temperature=temperature, max_tokens=max_tokens
        )
        choice = resp.choices[0]
        usage = getattr(resp, "usage", None)
        return LLMResult(
            text=(choice.message.content or "").strip(),
            requested_deployment=s.deployment,
            configured_model=s.model,
            reported_model=getattr(resp, "model", None),
            completion_id=getattr(resp, "id", None),
            prompt_tokens=getattr(usage, "prompt_tokens", None),
            completion_tokens=getattr(usage, "completion_tokens", None),
            total_tokens=getattr(usage, "total_tokens", None),
            finish_reason=choice.finish_reason,
        )
