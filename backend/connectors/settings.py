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
    checkpoint_db: Path = BACKEND_DIR / "var" / "checkpoints.sqlite"
    offline: bool = True  # serve GitHub from demo-company/issues instead of the network
    watch: bool = True  # start a run when a company ticket gets the `released` label
    poll_seconds: int = 30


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
    }
    return Settings(**{key: value for key, value in overrides.items() if value is not None})
