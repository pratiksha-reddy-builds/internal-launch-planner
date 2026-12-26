"""Semantic wiki search: wiki sections embedded through OpenRouter and stored
in Pinecone (index settings.pinecone_index, namespace settings.pinecone_namespace).

Same pattern as FuelPulse: a standard Pinecone index plus OpenRouter
embeddings, so it needs only the OpenRouter and Pinecone keys. The embedder
and index can be passed in, which is how the tests run without either.
"""

from collections.abc import Callable

from connectors.base import ToolError, tool
from connectors.settings import Settings
from connectors.wiki import SearchHit, WikiConnector

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class WikiSearchConnector:
    def __init__(self, settings: Settings, index=None, embed: Callable[[str], list[float]] | None = None) -> None:
        self.settings = settings
        self._index = index
        self._embed = embed

    def _embedder(self) -> Callable[[str], list[float]]:
        if self._embed is None:
            if not self.settings.openrouter_api_key:
                raise ToolError("wiki_search", "OPENROUTER_API_KEY is not set")
            from langchain_openai import OpenAIEmbeddings

            embeddings = OpenAIEmbeddings(
                model=self.settings.embed_model,
                openai_api_base=OPENROUTER_BASE_URL,
                openai_api_key=self.settings.openrouter_api_key,
                dimensions=self.settings.embed_dimensions,
                check_embedding_ctx_length=False,  # send text, not token ids: OpenRouter expects strings
            )
            self._embed = embeddings.embed_query
        return self._embed

    def _pinecone_index(self):
        if self._index is None:
            if not self.settings.pinecone_api_key:
                raise ToolError("wiki_search", "PINECONE_API_KEY is not set")
            from pinecone import Pinecone

            self._index = Pinecone(api_key=self.settings.pinecone_api_key).Index(self.settings.pinecone_index)
        return self._index

    @tool("wiki_search")
    def search(self, query: str, limit: int = 5) -> list[SearchHit]:
        vector = self._embedder()(query)
        result = self._pinecone_index().query(
            vector=vector, top_k=limit, namespace=self.settings.pinecone_namespace, include_metadata=True,
        )
        matches = result["matches"] if isinstance(result, dict) else result.matches
        hits = []
        for match in matches:
            meta = match["metadata"] if isinstance(match, dict) else match.metadata
            score = match["score"] if isinstance(match, dict) else match.score
            hits.append(SearchHit(
                path=meta["path"],
                title=f"{meta['title']} › {meta['heading']}",
                score=round(float(score), 3),
                snippet=meta["text"][:280],
            ))
        return hits


def wiki_chunks(wiki: WikiConnector) -> list[dict]:
    """One chunk per wiki section, with the metadata search() returns."""
    chunks = []
    for summary in wiki.list_pages():
        page = wiki.read_page(summary.path)
        for n, section in enumerate(page.sections):
            chunks.append({
                "id": f"{page.path}#{n}",
                "text": f"{page.title} — {section.heading}\n{section.text}",
                "metadata": {"path": page.path, "title": page.title, "heading": section.heading, "text": section.text},
            })
    return chunks
