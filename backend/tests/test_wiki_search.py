"""Pinecone wiki search tests with a fake index and embedder (no network, no keys)."""

import pytest

from connectors.base import ToolError, switches
from connectors.wiki import WikiConnector
from connectors.wiki_search import WikiSearchConnector, wiki_chunks
from newsroom.deps import build_deps
from newsroom.runner import LaunchRunner


class FakeIndex:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.queries = []

    def query(self, vector, top_k, namespace, include_metadata):
        self.queries.append({"top_k": top_k, "namespace": namespace, "dims": len(vector)})
        if self.fail:
            raise ConnectionError("Pinecone unreachable")
        return {"matches": [{
            "id": "design-docs/ask-fuelpulse.md#3",
            "score": 0.8123,
            "metadata": {
                "path": "design-docs/ask-fuelpulse.md", "title": "Design doc: Ask FuelPulse",
                "heading": "Limitations", "text": "Answers come only from the EIA document library.",
            },
        }]}


def connector(settings, index):
    return WikiSearchConnector(settings, index=index, embed=lambda text: [0.1] * settings.embed_dimensions)


def test_search_returns_hits_with_section_titles(settings):
    index = FakeIndex()
    hits = connector(settings, index).search("Ask FuelPulse limits")
    assert hits[0].title == "Design doc: Ask FuelPulse › Limitations"
    assert hits[0].score == 0.812
    assert index.queries[0] == {"top_k": 5, "namespace": "ridgeline", "dims": 1536}


def test_pinecone_failure_is_a_tool_error(settings):
    with pytest.raises(ToolError) as error:
        connector(settings, FakeIndex(fail=True)).search("anything")
    assert error.value.tool == "wiki_search"


def test_missing_keys_are_a_clear_tool_error(settings):
    with pytest.raises(ToolError, match="OPENROUTER_API_KEY"):
        WikiSearchConnector(settings).search("anything")


def test_wiki_search_switch(settings):
    switches.set("wiki_search", broken=True)
    with pytest.raises(ToolError):
        connector(settings, FakeIndex()).search("anything")


def test_every_wiki_section_becomes_a_chunk(settings):
    chunks = wiki_chunks(WikiConnector(settings))
    assert len({c["metadata"]["path"] for c in chunks}) == 10
    assert all(c["id"].startswith(c["metadata"]["path"] + "#") for c in chunks)


def _run_to_gate_2(settings, wiki_search):
    deps = build_deps(settings, sleep=lambda _: None)
    deps.wiki_search = wiki_search
    runner = LaunchRunner(deps)
    view = runner.start(2, run_id="search-test")
    view = runner.resume(view.run_id, {"decision": "approve"})  # Gate 1
    assert view.waiting_for["gate"] == "gate_2_plan"
    return view.state


def test_docs_researcher_uses_pinecone_and_hands_writers_the_house_style(settings):
    index = FakeIndex()
    state = _run_to_gate_2(settings, connector(settings, index))
    assert len(index.queries) == 1
    assert "Announcement style guide" in state["house_style"]
    assert "Words to avoid by audience" in state["house_style"]


def test_docs_researcher_falls_back_to_keyword_search_when_pinecone_fails(settings):
    state = _run_to_gate_2(settings, connector(settings, FakeIndex(fail=True)))
    notes = [e for e in state["errors"] if e.step == "docs_research"]
    assert notes and notes[-1].handled_by == "fallback"
    assert state["docs_research"].related_pages
