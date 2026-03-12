from __future__ import annotations

from typing import Iterable, List


def simple_text_chunker(text: str, max_chars: int = 1500, overlap: int = 200) -> List[str]:
    """
    Naive text chunker that splits long documents into overlapping windows.

    This keeps chunks within a reasonable size for embedding and retrieval while
    preserving enough context around boundaries.
    """

    if max_chars <= 0:
        raise ValueError("max_chars must be positive")

    chunks: List[str] = []
    start = 0
    length = len(text)

    while start < length:
        end = min(start + max_chars, length)
        chunks.append(text[start:end])
        if end == length:
            break
        start = end - overlap
        if start < 0:
            start = 0

    return chunks


def iter_chunks_from_documents(docs: Iterable[str], max_chars: int = 1500, overlap: int = 200) -> Iterable[str]:
    """
    Convenience generator that yields chunks across a collection of documents.
    """

    for doc in docs:
        for chunk in simple_text_chunker(doc, max_chars=max_chars, overlap=overlap):
            yield chunk

