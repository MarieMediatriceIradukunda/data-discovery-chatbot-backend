import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy import create_engine, text
from ..config import DATABASE_URL, EMBEDDING_MODEL_PATH, EMBEDDING_DIM
from typing import List, Dict
import os

engine = create_engine(DATABASE_URL, future=True)
model = SentenceTransformer(EMBEDDING_MODEL_PATH)


def embed_texts(texts: List[str], batch_size: int = 32) -> np.ndarray:
    """
    Embed a list of texts using SentenceTransformer.

    Parameters
    ----------
    texts : List[str]
        List of input texts.
    batch_size : int, optional
        Batch size for embedding.

    Returns
    -------
    np.ndarray
        Embeddings of shape (len(texts), EMBEDDING_DIM).
    """
    if not texts:
        return np.zeros((0, EMBEDDING_DIM), dtype=np.float32)
    embs = model.encode(
        texts, batch_size=batch_size, show_progress_bar=False, convert_to_numpy=True
    )
    return embs.astype(np.float32)


def _emb_to_str(emb: np.ndarray) -> str:
    return "[" + ",".join(map(str, emb.tolist())) + "]"


def upsert_chunks(source_file: str, chunks_meta: List[Dict]):
    """
    chunks_meta: list of dict { 'title', 'text', 'page', 'chunk_id', 'metadata' }
    Stores embeddings + metadata in Postgres in batch.
    """
    texts = [c["text"] for c in chunks_meta]
    embs = embed_texts(texts)
    with engine.begin() as conn:
        for c, emb in zip(chunks_meta, embs):
            emb_str = _emb_to_str(emb)
            meta_json = json.dumps(c.get("metadata", {}))
            conn.execute(
                text(
                    """
                    INSERT INTO documents (title, content, embedding, metadata, source_file, page, chunk_id)
                    VALUES (:title, :content, CAST(:emb AS vector), CAST(:meta AS jsonb), :file, :page, :chunk)
                    """
                ),
                {
                    "title": c.get("title"),
                    "content": c["text"],
                    "emb": emb_str,
                    "meta": meta_json,
                    "file": source_file,
                    "page": c.get("page"),
                    "chunk": c.get("chunk_id"),
                },
            )


def query_similar(question: str, k: int = 5):
    """
    Return a list of rows (dict) with nearest documents to the question.
    """
    q_emb = embed_texts([question])[0]
    q_str = _emb_to_str(q_emb)
    with engine.connect() as conn:
        res = conn.execute(
            text(
                """
                SELECT id, title, content, source_file, page, chunk_id, metadata, (embedding <-> CAST(:q AS vector)) AS distance
                FROM documents
                ORDER BY embedding <-> CAST(:q AS vector)
                LIMIT :k
                """
            ),
            {"q": q_str, "k": k},
        )
        rows = []
        for r in res:
            rows.append(
                {
                    "id": r[0],
                    "title": r[1],
                    "content": r[2],
                    "source_file": r[3],
                    "page": r[4],
                    "chunk_id": r[5],
                    "metadata": r[6],
                    "distance": r[7],
                }
            )
        return rows


def check_if_already_embedded(pdf_path: str) -> bool:
    """
    Check if a PDF has already been embedded in the vector database.

    This uses a small .embedded marker file as a simple cache.
    Replace with an actual DB check if you track embeddings elsewhere.
    """
    flag_file = f"{pdf_path}.embedded"
    return os.path.exists(flag_file)


def mark_as_embedded(pdf_path: str):
    """
    Create a marker file to indicate that this PDF was successfully embedded.
    """
    flag_file = f"{pdf_path}.embedded"
    with open(flag_file, "w") as f:
        f.write("done")
