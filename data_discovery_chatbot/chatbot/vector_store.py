import uuid

from sqlalchemy import create_engine, text

from ..config import DATABASE_URL
from .embeddings import get_embedding_model
from .logger import setup_logger

logger = setup_logger("VectorStore")

engine = create_engine(DATABASE_URL, future=True)
embedding_model = get_embedding_model()


def upsert_chunks(chunks):
    texts = [c.page_content for c in chunks]
    embeddings = embedding_model.embed_documents(texts)

    with engine.begin() as conn:
        for c, emb in zip(chunks, embeddings):
            if "chunk_id" not in c.metadata:
                c.metadata["chunk_id"] = str(uuid.uuid4())

            conn.execute(
                text(
                    """
                INSERT INTO documents (content, embedding, metadata, source_file, page, chunk_id)
                VALUES (:content, :embedding, :metadata, :source, :page, :chunk_id)
                ON CONFLICT (chunk_id)
                DO UPDATE SET content = EXCLUDED.content,
                              embedding = EXCLUDED.embedding
                """
                ),
                {
                    "content": c.page_content,
                    "embedding": emb,
                    "metadata": c.metadata,
                    "source": c.metadata.get("source"),
                    "page": c.metadata.get("page"),
                    "chunk_id": c.metadata["chunk_id"],
                },
            )


def query_similar(question: str, k: int = 3):
    q_emb = embedding_model.embed_query(question)
    q_emb_str = "ARRAY[" + ",".join(map(str, q_emb)) + "]::vector"

    with engine.connect() as conn:
        rows = conn.execute(
            text(
                f"""
            SELECT content
            FROM documents
            ORDER BY embedding <-> {q_emb_str}
            LIMIT :k
            """
            ),
            {"k": k},
        ).fetchall()

    return [r[0] for r in rows]
