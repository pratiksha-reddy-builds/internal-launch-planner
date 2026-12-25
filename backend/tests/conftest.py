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
    """Real demo-company data, with outbox and memory in a temporary folder and no token."""
    return Settings(
        demo_company_dir=REPO_ROOT / "demo-company",
        outbox_dir=tmp_path / "outbox",
        memory_file=tmp_path / "memory" / "launches.json",
    )
