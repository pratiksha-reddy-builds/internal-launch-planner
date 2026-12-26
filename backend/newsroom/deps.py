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
from connectors.wiki_search import WikiSearchConnector
from newsroom.llm import StructuredModel, build_models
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
    wiki_search: WikiSearchConnector | None = None  # Pinecone; None means keyword search only


def build_deps(settings: Settings, *, offline: bool = True, sleep: Callable[[float], None] = time.sleep) -> Deps:
    """offline=True serves GitHub from demo-company/issues instead of the network."""
    local = LocalGitHub(settings.demo_company_dir / "issues", settings.company_repo) if offline else None
    return Deps(
        settings=settings,
        github=GitHubConnector(settings, transport=local.transport() if local else None),
        wiki=WikiConnector(settings),
        directory=DirectoryConnector(settings),
        outbox=OutboxConnector(settings),
        memory=MemoryStore(settings.memory_file, settings.memory_seed),
        models=build_models(settings),
        sleep=sleep,
        local_github=local,
        wiki_search=WikiSearchConnector(settings) if settings.pinecone_api_key and settings.openrouter_api_key else None,
    )
