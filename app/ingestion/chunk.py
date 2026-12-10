"""Chunking with version metadata."""
from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    chunk_index: int
    product: str = ""
    version: str = ""
    document: str = ""
    section: str = ""

    @property
    def chunk_id(self) -> str:
        return f"{self.product}:{self.version}:{self.document}:{self.chunk_index}"


def chunk_text(
    text: str,
    size: int = 900,
    overlap: int = 120,
    *,
    product: str = "",
    version: str = "",
    document: str = "",
    section: str = "",
) -> list[Chunk]:
    """Split text into overlapping chunks that carry version metadata."""
    if size <= overlap:
        raise ValueError("size must be greater than overlap")
    chunks: list[Chunk] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        part = text[start:end].strip()
        if part:
            chunks.append(
                Chunk(part, len(chunks), product, version, document, section)
            )
        if end == len(text):
            break
        start = end - overlap
    return chunks


def chunk_sections(
    sections,
    *,
    product: str,
    version: str,
    document: str,
    size: int = 900,
    overlap: int = 120,
) -> list[Chunk]:
    """Chunk each section separately so every chunk keeps its section title."""
    chunks: list[Chunk] = []
    for section in sections:
        for chunk in chunk_text(
            section.text, size, overlap,
            product=product, version=version, document=document, section=section.title,
        ):
            chunk.chunk_index = len(chunks)
            chunks.append(chunk)
    return chunks
