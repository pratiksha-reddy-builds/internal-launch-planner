"""Connector settings, read from backend/.env only.

Values never come from the shell environment, so keys set globally on this
machine are never picked up by accident.
"""

from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent


class Settings(BaseModel):
    github_token: str | None = None
    company_repo: str = "pratiksha-reddy-builds/internal-launch-planner"
    company_label: str = "ridgeline"
    fuelpulse_repo: str = "pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump"
    demo_company_dir: Path = REPO_ROOT / "demo-company"
    outbox_dir: Path = BACKEND_DIR / "var" / "outbox"
    memory_file: Path = BACKEND_DIR / "var" / "memory" / "launches.json"
    memory_seed: Path = REPO_ROOT / "demo-company" / "memory" / "seed-launches.json"
    checkpoint_db: Path = BACKEND_DIR / "var" / "checkpoints.sqlite"
    offline: bool = True  # serve GitHub from demo-company/issues instead of the network
    watch: bool = True  # start a run when a company ticket gets the `released` label
    poll_seconds: int = 30

    # Models: "placeholder" (canned answers, no key) or "openrouter"
    models_backend: str = "placeholder"
    openrouter_api_key: str | None = None
    model_main: str = "anthropic/claude-sonnet-5.6"
    model_fast: str = "anthropic/claude-haiku-5.5"
    model_critic: str = "mistralai/mistral-5-flash"
    max_output_tokens: int = 4000  # caps each answer; OpenRouter reserves credit for the maximum
    # Hidden step-by-step reasoning per role: "off" (model default, no setting sent), "low", "medium" or
    # "high". It counts against the answer cap and costs money. Claude Sonnet 5.6 always reasons, so
    # main uses "low" to keep it small.
    reasoning_main: str = "low"
    reasoning_fast: str = "off"
    reasoning_critic: str = "low"
    embed_model: str = "openai/text-embedding-3-small"
    embed_dimensions: int = 1536

    # Pinecone (Docs Researcher's wiki search). Without a key, keyword search is used.
    pinecone_api_key: str | None = None
    pinecone_index: str = "newsroom-wiki"
    pinecone_namespace: str = "ridgeline"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"


def _flag(value: str | None) -> bool | None:
    return None if value is None else value.strip().lower() in {"1", "true", "yes"}


def load_settings(env_file: Path = BACKEND_DIR / ".env") -> Settings:
    values = dotenv_values(env_file) if env_file.exists() else {}
    overrides = {
        "github_token": values.get("GITHUB_TOKEN") or None,
        "company_repo": values.get("GITHUB_COMPANY_REPO"),
        "company_label": values.get("GITHUB_COMPANY_LABEL"),
        "offline": _flag(values.get("NEWSROOM_OFFLINE")),
        "watch": _flag(values.get("NEWSROOM_WATCH")),
        "poll_seconds": values.get("NEWSROOM_POLL_SECONDS"),
        "models_backend": values.get("NEWSROOM_MODELS"),
        "openrouter_api_key": values.get("OPENROUTER_API_KEY") or None,
        "model_main": values.get("MODEL_MAIN") or None,
        "model_fast": values.get("MODEL_FAST") or None,
        "model_critic": values.get("MODEL_CRITIC") or None,
        "max_output_tokens": values.get("MAX_OUTPUT_TOKENS") or None,
        "reasoning_main": values.get("REASONING_MAIN") or None,
        "reasoning_fast": values.get("REASONING_FAST") or None,
        "reasoning_critic": values.get("REASONING_CRITIC") or None,
        "pinecone_api_key": values.get("PINECONE_API_KEY") or None,
        "pinecone_index": values.get("PINECONE_INDEX") or None,
    }
    return Settings(**{key: value for key, value in overrides.items() if value is not None})
