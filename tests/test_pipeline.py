from app.config import Settings
from app.ingestion.pipeline import build_rows
from app.retrieval.embeddings import HashingEmbedder

HTML = "<h1>Config</h1><p>Timeout is 30 seconds.</p><h2>Pool</h2><p>Pool size is 10.</p>"


def docs():
    base = {"product": "pg", "licence": "MIT", "retrieved_on": "2026-01-01"}
    return [
        {**base, "version": "15", "url": "https://d/15/config", "html": HTML},
        {**base, "version": "15", "url": "https://d/15/copy", "html": HTML},  # duplicate page
        {**base, "version": "16", "url": "https://d/16/config", "html": HTML},  # other version
    ]


def test_pipeline_dedupes_within_a_version_but_keeps_other_versions():
    rows = build_rows(docs(), HashingEmbedder(16))
    assert {r["version"] for r in rows} == {"15", "16"}
    assert sum(r["version"] == "15" for r in rows) == 2  # two sections, duplicate page dropped
    assert len({(r["version"], r["content_hash"]) for r in rows}) == len(rows)


def test_rows_carry_metadata_for_storage():
    row = build_rows(docs()[:1], HashingEmbedder(16))[0]
    assert row["section_title"] == "Config"
    assert row["licence"] == "MIT" and row["document_url"].startswith("https://")
    assert row["embedding"].startswith("[") and row["embedding"].endswith("]")


def test_empty_input_gives_no_rows():
    assert build_rows([], HashingEmbedder(16)) == []


def test_settings_read_env_and_convert_url(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# comment\nMIN_EVIDENCE_SCORE=0.5\nEMBEDDING_DIM=8\n")
    s = Settings.from_env(str(env))
    assert s.min_evidence_score == 0.5 and s.embedding_dim == 8
    assert s.psycopg_url.startswith("postgresql://")
