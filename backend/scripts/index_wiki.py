"""Index the Ridgeline wiki into Pinecone for the Docs Researcher.

    cd backend
    .venv/bin/python scripts/index_wiki.py --dry-run   # chunk and count, no network
    .venv/bin/python scripts/index_wiki.py             # embed (OpenRouter) and upsert (Pinecone)

Needs OPENROUTER_API_KEY and PINECONE_API_KEY in backend/.env. Creates the
index if it doesn't exist and replaces this namespace's chunks.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from connectors.settings import load_settings  # noqa: E402
from connectors.wiki import WikiConnector  # noqa: E402
from connectors.wiki_search import OPENROUTER_BASE_URL, wiki_chunks  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="chunk and count only")
    args = parser.parse_args()

    settings = load_settings()
    chunks = wiki_chunks(WikiConnector(settings))
    print(f"{len(chunks)} sections from {len({c['metadata']['path'] for c in chunks})} wiki pages")
    if args.dry_run:
        return
    if not (settings.openrouter_api_key and settings.pinecone_api_key):
        sys.exit("Add OPENROUTER_API_KEY and PINECONE_API_KEY to backend/.env first.")

    from langchain_openai import OpenAIEmbeddings
    from pinecone import Pinecone, ServerlessSpec

    embedder = OpenAIEmbeddings(
        model=settings.embed_model,
        openai_api_base=OPENROUTER_BASE_URL,
        openai_api_key=settings.openrouter_api_key,
        dimensions=settings.embed_dimensions,
        check_embedding_ctx_length=False,
    )
    pc = Pinecone(api_key=settings.pinecone_api_key)
    if not pc.has_index(settings.pinecone_index):
        print(f"creating index {settings.pinecone_index} ({settings.embed_dimensions} dims, cosine)")
        pc.create_index(
            name=settings.pinecone_index, dimension=settings.embed_dimensions, metric="cosine",
            spec=ServerlessSpec(cloud=settings.pinecone_cloud, region=settings.pinecone_region),
        )
    index = pc.Index(settings.pinecone_index)
    namespace = settings.pinecone_namespace
    if namespace in {n.name for n in index.list_namespaces()}:
        index.delete(delete_all=True, namespace=namespace)

    vectors = embedder.embed_documents([c["text"] for c in chunks])
    index.upsert(
        vectors=[{"id": c["id"], "values": v, "metadata": c["metadata"]} for c, v in zip(chunks, vectors)],
        namespace=namespace, batch_size=100, show_progress=False,
    )
    print(f"upserted {len(chunks)} sections to {settings.pinecone_index}/{namespace}")


if __name__ == "__main__":
    main()
