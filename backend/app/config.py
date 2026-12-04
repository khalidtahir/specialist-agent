import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _env(*names: str, default: str = "") -> str:
    for n in names:
        v = os.getenv(n)
        if v:
            return v
    return default


@dataclass(frozen=True)
class Settings:
    endpoint: str
    api_key: str
    deployment: str
    model: str
    api_version: str
    app_name: str
    app_description: str


def get_settings() -> Settings:
    deployment = _env("AZURE_FOUNDRY_DEPLOYMENT", "AZURE_OPENAI_DEPLOYMENT")
    model = _env("AZURE_FOUNDRY_MODEL", "AZURE_OPENAI_MODEL", default=deployment)
    return Settings(
        endpoint=_env("AZURE_FOUNDRY_ENDPOINT", "AZURE_OPENAI_ENDPOINT").rstrip("/"),
        api_key=_env("AZURE_FOUNDRY_API_KEY", "AZURE_OPENAI_API_KEY"),
        deployment=deployment or model,
        model=model,
        api_version=_env("AZURE_FOUNDRY_API_VERSION", "AZURE_OPENAI_API_VERSION", default="2024-10-21"),
        app_name=_env("APP_NAME", default="Multi-Agent Application"),
        app_description=_env("APP_DESCRIPTION", default="Routes questions to specialist agents"),
    )
