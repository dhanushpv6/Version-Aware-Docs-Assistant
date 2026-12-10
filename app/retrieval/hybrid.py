"""Hybrid search: PostgreSQL full-text plus pgvector, merged with RRF.

The product and version filter is part of the SQL of both channels. It is applied
before ranking, so chunks from other versions can never reach the answer.
"""
from dataclasses import dataclass

from app.retrieval.embeddings import Embedder, vector_literal
from app.retrieval.fusion import reciprocal_rank_fusion

MODES = ("fulltext", "vector", "hybrid")


@dataclass(frozen=True)
class SearchFilter:
    product: str
    version: str

    def __post_init__(self) -> None:
        if not self.product.strip() or not self.version.strip():
            raise ValueError("product and version are required")


@dataclass
class Hit:
    chunk_id: int
    document_url: str
    section_title: str
    version: str
    content: str
    score: float


_COLUMNS = "id, document_url, section_title, version, content"

_FULL_TEXT = f"""
SELECT {_COLUMNS},
       ts_rank_cd(content_tsv, websearch_to_tsquery('english', %(q)s)) AS score
FROM doc_chunks
WHERE product = %(product)s {{version_clause}}
  AND content_tsv @@ websearch_to_tsquery('english', %(q)s)
ORDER BY score DESC
LIMIT %(limit)s
"""

_VECTOR = f"""
SELECT {_COLUMNS},
       1 - (embedding <=> %(emb)s::vector) AS score
FROM doc_chunks
WHERE product = %(product)s {{version_clause}}
  AND embedding IS NOT NULL
ORDER BY embedding <=> %(emb)s::vector
LIMIT %(limit)s
"""

_VERSION_CLAUSE = "AND version = %(version)s"


def build_sql(template: str, enforce_version: bool) -> str:
    return template.format(version_clause=_VERSION_CLAUSE if enforce_version else "")


def _fetch(conn, sql: str, params: dict) -> list[Hit]:
    return [Hit(*row[:5], float(row[5])) for row in conn.execute(sql, params).fetchall()]


def hybrid_search(
    conn,
    question: str,
    flt: SearchFilter,
    embedder: Embedder,
    *,
    mode: str = "hybrid",
    limit: int = 20,
    enforce_version: bool = True,
) -> list[Hit]:
    """Search one product.

    ``enforce_version=False`` exists only so the evaluation can measure how many
    wrong-version results appear without the filter. The API always enforces it.
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    params = {"q": question, "product": flt.product, "version": flt.version, "limit": limit}
    if enforce_version is False:
        params.pop("version")

    ft_hits = vec_hits = []
    if mode in ("fulltext", "hybrid"):
        ft_hits = _fetch(conn, build_sql(_FULL_TEXT, enforce_version), params)
    if mode in ("vector", "hybrid"):
        emb = vector_literal(embedder.embed([question])[0])
        vec_hits = _fetch(conn, build_sql(_VECTOR, enforce_version), {**params, "emb": emb})

    if mode == "fulltext":
        return ft_hits[:limit]
    if mode == "vector":
        return vec_hits[:limit]

    by_id = {h.chunk_id: h for h in ft_hits + vec_hits}
    fused = reciprocal_rank_fusion(
        [[h.chunk_id for h in ft_hits], [h.chunk_id for h in vec_hits]]
    )
    result = []
    for chunk_id, score in fused[:limit]:
        hit = by_id[chunk_id]
        hit.score = score
        result.append(hit)
    return result
