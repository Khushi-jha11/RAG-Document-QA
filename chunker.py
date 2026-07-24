"""Split long documents into overlapping word-based chunks for embedding."""

import re


def chunk_text(text, chunk_size=220, overlap=40):
    """
    Splits text into overlapping chunks of roughly `chunk_size` words each,
    with `overlap` words repeated between consecutive chunks so context
    isn't lost at chunk boundaries.
    """
    normalized = re.sub(r"[ \t]+", " ", text).strip()
    # Keep paragraph breaks but collapse excessive blank lines
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)

    words = normalized.split(" ")
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        chunk = " ".join(chunk_words).strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(words):
            break
        start = end - overlap
    return chunks
