"""Settings read from environment variables (and an optional .env file)."""
import os
from dataclasses import dataclass
from pathlib import Path


def _read_dotenv(path: str = ".env") -> dict[str, str]:
    values: dict[str, str] = {}
    file = Path(path)
    if file.is_file():
        for line in file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip()
    return values


@dataclass(frozen=True)
class Settings:
    database_url: str = "postgresql+psycopg://docs:docs@localhost:5432/docs_assistant"
    embedding_backend: str = "hashing"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = 384
    llm_provider: str = "extractive"
    llm_base_url: str = ""
    llm_model: str = ""
    llm_api_key: str = ""
    min_evidence_score: float = 0.02

    @property
    def psycopg_url(self) -> str:
        return self.database_url.replace("postgresql+psycopg://", "postgresql://")

    @classmethod
    def from_env(cls, dotenv_path: str = ".env") -> "Settings":
        env = {**_read_dotenv(dotenv_path), **os.environ}
        default = cls()
        return cls(
            database_url=env.get("DATABASE_URL", default.database_url),
            embedding_backend=env.get("EMBEDDING_BACKEND", default.embedding_backend),
            embedding_model=env.get("EMBEDDING_MODEL", default.embedding_model),
            embedding_dim=int(env.get("EMBEDDING_DIM", default.embedding_dim)),
            llm_provider=env.get("LLM_PROVIDER", default.llm_provider),
            llm_base_url=env.get("LLM_BASE_URL", default.llm_base_url),
            llm_model=env.get("LLM_MODEL", default.llm_model),
            llm_api_key=env.get("LLM_API_KEY", default.llm_api_key),
            min_evidence_score=float(env.get("MIN_EVIDENCE_SCORE", default.min_evidence_score)),
        )
