# vector_store.py
from sqlalchemy import create_engine, text
from embeddings import get_embedding_model
from config import DATABASE_URL
from logger import setup_logger

logger = setup_logger("VectorStore")

engine = create_engine(DATABASE_URL, future=True)
embedding_model = get_embedding_model()


def upsert_chunks(chunks):
    texts = [c.page_content for c in chunks]
    embeddings = embedding_model.embed_documents(texts)

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO documents (content, metadata, source_file, page, chunk_id, embedding)
                SELECT :content, :metadata, :source, :page, :chunk_id, :embedding
                """
            ),
            [
                {
                    "content": c.page_content,
                    "metadata": c.metadata,
                    "source": c.metadata.get("source"),
                    "page": c.metadata.get("page"),
                    "chunk_id": c.metadata.get("chunk_id"),
                    "embedding": emb,
                }
                for c, emb in zip(chunks, embeddings)
            ],
        )

    logger.info(f"Upserted {len(chunks)} chunks")


def query_similar(question: str, k: int = 2):
    q_emb = embedding_model.embed_query(question)

    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT content
                FROM documents
                ORDER BY embedding <-> :q
                LIMIT :k
                """
            ),
            {"q": q_emb, "k": k},
        ).fetchall()

    return [r[0] for r in rows]
