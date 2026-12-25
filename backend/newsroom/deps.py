"""Everything the agents need, built once per app or test: connectors, models,
memory and a sleep function (zero in tests, so retries don't wait)."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field

from connectors.directory import DirectoryConnector
from connectors.github import GitHubConnector
from connectors.local_github import LocalGitHub
from connectors.outbox import OutboxConnector
from connectors.settings import Settings
from connectors.wiki import WikiConnector
from newsroom.llm import PlaceholderModel, StructuredModel
from newsroom.memory import MemoryStore


@dataclass
class Deps:
    settings: Settings
    github: GitHubConnector
    wiki: WikiConnector
    directory: DirectoryConnector
    outbox: OutboxConnector
    memory: MemoryStore
    models: dict[str, StructuredModel]
    sleep: Callable[[float], None] = time.sleep
    local_github: LocalGitHub | None = field(default=None, repr=False)


def build_deps(settings: Settings, *, offline: bool = True, sleep: Callable[[float], None] = time.sleep) -> Deps:
    """offline=True serves GitHub from demo-company/issues instead of the network."""
    local = LocalGitHub(settings.demo_company_dir / "issues", settings.company_repo) if offline else None
    return Deps(
        settings=settings,
        github=GitHubConnector(settings, transport=local.transport() if local else None),
        wiki=WikiConnector(settings),
        directory=DirectoryConnector(settings),
        outbox=OutboxConnector(settings),
        memory=MemoryStore(settings.memory_file),
        models={role: PlaceholderModel(name=f"placeholder-{role}") for role in ("main", "nebius", "critic")},
        sleep=sleep,
        local_github=local,
    )
