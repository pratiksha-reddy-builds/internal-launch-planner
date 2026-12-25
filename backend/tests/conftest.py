import pytest

from connectors.base import switches
from connectors.settings import REPO_ROOT, Settings


@pytest.fixture(autouse=True)
def reset_switches():
    switches.reset()
    yield
    switches.reset()


@pytest.fixture
def settings(tmp_path) -> Settings:
    """Real demo-company data; outbox, memory and checkpoints in a temporary folder; no token; no watcher."""
    return Settings(
        demo_company_dir=REPO_ROOT / "demo-company",
        outbox_dir=tmp_path / "outbox",
        memory_file=tmp_path / "memory" / "launches.json",
        checkpoint_db=tmp_path / "checkpoints.sqlite",
        watch=False,
    )
