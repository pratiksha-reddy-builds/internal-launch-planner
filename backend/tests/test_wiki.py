import pytest

from connectors.base import ToolError, switches
from connectors.wiki import WikiConnector


@pytest.fixture
def wiki(settings):
    return WikiConnector(settings)


def test_lists_all_wiki_pages(wiki):
    paths = {page.path for page in wiki.list_pages()}
    assert len(paths) == 10
    assert "design-docs/ask-fuelpulse.md" in paths


def test_reads_page_into_sections(wiki):
    page = wiki.read_page("design-docs/ask-fuelpulse.md")
    assert page.title == "Design doc: Ask FuelPulse"
    headings = [section.heading for section in page.sections]
    assert "Limitations" in headings
    assert "Who uses this" in headings


def test_search_finds_the_real_time_rule(wiki):
    hits = wiki.search("real-time")
    assert any(hit.path == "glossary.md" for hit in hits)


@pytest.mark.parametrize("path", ["../directory/staff.csv", "../../backend/.env", "glossary.txt"])
def test_refuses_paths_outside_the_wiki(wiki, path):
    with pytest.raises(ToolError):
        wiki.read_page(path)


def test_missing_page_is_a_tool_error(wiki):
    with pytest.raises(ToolError):
        wiki.read_page("design-docs/does-not-exist.md")


def test_wiki_switch(wiki):
    switches.set("wiki", broken=True)
    with pytest.raises(ToolError):
        wiki.list_pages()
