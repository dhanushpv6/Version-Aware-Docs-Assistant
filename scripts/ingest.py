"""Fetch, parse, embed and store documentation listed in a sources file."""
import argparse
import asyncio
import sys

from app.config import Settings
from app.db.repository import connect, init_schema, insert_chunks
from app.ingestion.fetcher import fetch_text
from app.ingestion.pipeline import build_rows
from app.ingestion.sources import load_sources
from app.retrieval.embeddings import get_embedder


async def _fetch_all(sources) -> list[dict]:
    documents = []
    for source in sources:
        try:
            html = await fetch_text(source.url)
        except Exception as error:  # report and continue with the other sources
            print(f"skipped {source.url}: {error}", file=sys.stderr)
            continue
        documents.append(
            {
                "product": source.product, "version": source.version, "url": source.url,
                "licence": source.licence, "retrieved_on": source.retrieved_on, "html": html,
            }
        )
    return documents


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", default="data/sources/sources.json")
    args = parser.parse_args()

    settings = Settings.from_env()
    sources = load_sources(args.sources)
    documents = asyncio.run(_fetch_all(sources))
    rows = build_rows(documents, get_embedder(settings))

    with connect(settings) as conn:
        init_schema(conn)
        inserted = insert_chunks(conn, rows)
    print(f"fetched {len(documents)} page(s), prepared {len(rows)} chunk(s), inserted {inserted}")


if __name__ == "__main__":
    main()
