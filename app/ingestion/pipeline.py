"""Turn fetched documents into database rows."""
from datetime import date

from app.ingestion.chunk import chunk_sections
from app.ingestion.clean import content_hash
from app.ingestion.dedupe import deduplicate
from app.ingestion.parse import Section, parse_html
from app.retrieval.embeddings import Embedder, vector_literal


def build_rows(
    documents: list[dict], embedder: Embedder, *, size: int = 900, overlap: int = 120
) -> list[dict]:
    """Parse, deduplicate, chunk and embed documents.

    Each document needs ``product``, ``version``, ``url``, ``licence`` and either
    ``html`` or ``text``. Duplicates are dropped at document level and again at
    chunk level (within the same product and version).
    """
    prepared = []
    for doc in documents:
        sections = parse_html(doc["html"]) if "html" in doc else [Section("", doc["text"])]
        prepared.append(
            {**doc, "sections": sections, "text": "\n\n".join(s.text for s in sections)}
        )

    candidates = []
    for doc in deduplicate(prepared):
        chunks = chunk_sections(
            doc["sections"],
            product=doc["product"], version=doc["version"], document=doc["url"],
            size=size, overlap=overlap,
        )
        candidates.extend((doc, chunk) for chunk in chunks)

    seen, unique = set(), []
    for doc, chunk in candidates:
        key = (doc["product"], doc["version"], content_hash(chunk.text))
        if key not in seen:
            seen.add(key)
            unique.append((doc, chunk, key[2]))

    vectors = embedder.embed([chunk.text for _, chunk, _ in unique]) if unique else []
    retrieved_on = date.today().isoformat()
    return [
        {
            "product": doc["product"],
            "version": doc["version"],
            "document_url": doc["url"],
            "section_title": chunk.section,
            "chunk_index": chunk.chunk_index,
            "content": chunk.text,
            "content_hash": digest,
            "licence": doc["licence"],
            "retrieved_on": doc.get("retrieved_on") or retrieved_on,
            "embedding": vector_literal(vec),
        }
        for (doc, chunk, digest), vec in zip(unique, vectors)
    ]
