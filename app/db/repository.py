"""Plain-SQL access to PostgreSQL."""
from pathlib import Path

from app.config import Settings

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

INSERT_SQL = """
INSERT INTO doc_chunks
    (product, version, document_url, section_title, chunk_index, content,
     content_hash, licence, retrieved_on, embedding)
VALUES
    (%(product)s, %(version)s, %(document_url)s, %(section_title)s, %(chunk_index)s,
     %(content)s, %(content_hash)s, %(licence)s, %(retrieved_on)s, %(embedding)s::vector)
ON CONFLICT (product, version, content_hash) DO NOTHING
"""

VERSIONS_SQL = "SELECT DISTINCT version FROM doc_chunks WHERE product = %(product)s ORDER BY version"


def connect(settings: Settings | None = None):
    import psycopg

    settings = settings or Settings.from_env()
    return psycopg.connect(settings.psycopg_url)


def init_schema(conn) -> None:
    conn.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()


def insert_chunks(conn, rows: list[dict]) -> int:
    """Insert chunk rows; rows whose (product, version, content_hash) exist are skipped."""
    with conn.cursor() as cur:
        cur.executemany(INSERT_SQL, rows)
        inserted = cur.rowcount
    conn.commit()
    return inserted


def list_versions(conn, product: str) -> list[str]:
    return [row[0] for row in conn.execute(VERSIONS_SQL, {"product": product}).fetchall()]
