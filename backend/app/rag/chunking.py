"""Text normalization and chunk-boundary utilities."""
import re
from ..core.config import CHUNK_SIZE, CHUNK_OVERLAP

def clean_text(text: str) -> str:
    """Normalize extracted PDF text without changing its meaning."""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_text(
    text: str,
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """Split text into word-based chunks (size/overlap are word counts)."""
    if size <= 0:
        raise ValueError("CHUNK_SIZE must be greater than zero.")
    if overlap < 0 or overlap >= size:
        raise ValueError(
            "CHUNK_OVERLAP must be non-negative and smaller than CHUNK_SIZE."
        )

    words = text.split()
    if not words:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = end - overlap
    return chunks


