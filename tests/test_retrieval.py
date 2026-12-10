import math

import pytest

from app.retrieval.embeddings import HashingEmbedder, get_embedder, vector_literal
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.hybrid import SearchFilter, build_sql, hybrid_search, _FULL_TEXT, _VECTOR


class FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows


class FakeConn:
    """Records every query and returns canned rows keyed by channel."""

    def __init__(self, fulltext_rows, vector_rows):
        self.calls = []
        self._ft, self._vec = fulltext_rows, vector_rows

    def execute(self, sql, params):
        self.calls.append((sql, params))
        return FakeResult(self._ft if "content_tsv @@" in sql else self._vec)


def row(i, score, version="16"):
    return (i, f"https://docs/{i}", f"Section {i}", version, f"content {i}", score)


def test_embedder_is_deterministic_normalised_and_sized():
    e = HashingEmbedder(64)
    a, b = e.embed(["connection pool timeout"]), e.embed(["connection pool timeout"])
    assert a == b and len(a[0]) == 64
    assert math.isclose(sum(x * x for x in a[0]), 1.0, rel_tol=1e-9)


def test_embedder_places_similar_text_closer():
    e = HashingEmbedder(384)
    q, near, far = e.embed(["set the connection timeout", "connection timeout setting",
                            "render the user interface theme"])
    dot = lambda x, y: sum(p * r for p, r in zip(x, y))  # noqa: E731
    assert dot(q, near) > dot(q, far)


def test_get_embedder_rejects_unknown_backend():
    from app.config import Settings

    with pytest.raises(ValueError):
        get_embedder(Settings(embedding_backend="nope"))


def test_vector_literal_format():
    assert vector_literal([0.5, -1.0]) == "[0.500000,-1.000000]"


def test_rrf_rewards_agreement_between_channels():
    fused = reciprocal_rank_fusion([[1, 2, 3], [3, 2, 9]])
    order = [item for item, _ in fused]
    assert order[0] in (2, 3) and set(order) == {1, 2, 3, 9}
    assert fused[0][1] > fused[-1][1]


def test_search_filter_requires_product_and_version():
    with pytest.raises(ValueError):
        SearchFilter("pg", " ")


def test_both_channels_filter_by_version():
    conn = FakeConn([row(1, 0.9)], [row(2, 0.8)])
    hybrid_search(conn, "timeout", SearchFilter("pg", "16"), HashingEmbedder(8))
    assert len(conn.calls) == 2
    for sql, params in conn.calls:
        assert "version = %(version)s" in sql
        assert params["version"] == "16" and params["product"] == "pg"


def test_unfiltered_baseline_drops_version_clause_only_when_asked():
    assert "version = %(version)s" in build_sql(_FULL_TEXT, True)
    assert "version = %(version)s" not in build_sql(_VECTOR, False)
    conn = FakeConn([row(1, 0.9)], [])
    hybrid_search(conn, "q", SearchFilter("pg", "16"), HashingEmbedder(8),
                  mode="fulltext", enforce_version=False)
    sql, params = conn.calls[0]
    assert "version = %(version)s" not in sql and "version" not in params


def test_modes_only_run_the_channels_they_need():
    conn = FakeConn([row(1, 0.9)], [row(2, 0.8)])
    hits = hybrid_search(conn, "q", SearchFilter("pg", "16"), HashingEmbedder(8), mode="vector")
    assert len(conn.calls) == 1 and [h.chunk_id for h in hits] == [2]
    with pytest.raises(ValueError):
        hybrid_search(conn, "q", SearchFilter("pg", "16"), HashingEmbedder(8), mode="bogus")


def test_hybrid_fuses_and_ranks_chunk_found_by_both_channels_first():
    conn = FakeConn([row(1, 0.9), row(7, 0.5)], [row(7, 0.9), row(2, 0.4)])
    hits = hybrid_search(conn, "q", SearchFilter("pg", "16"), HashingEmbedder(8))
    assert hits[0].chunk_id == 7
    assert {h.chunk_id for h in hits} == {1, 2, 7}
