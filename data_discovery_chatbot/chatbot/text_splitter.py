from typing import List


def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Simple character-based splitter with overlap.
    Returns list of chunks.
    """
    if not text:
        return []
    text = text.replace("\r\n", "\n")
    length = len(text)
    if length <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        if end >= length:
            break
        start = end - overlap
    return chunks
