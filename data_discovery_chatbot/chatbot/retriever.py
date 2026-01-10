# retriever.py
from sqlalchemy import create_engine, text
from embeddings import get_embedding_model
from ..config import DATABASE_URL
from logger import setup_logger

logger = setup_logger("Retriever")

engine = create_engine(DATABASE_URL, future=True)
embedding_model = get_embedding_model()


def retrieve_context(question: str, k: int = 2) -> str:
    logger.info("Embedding user question")
    query_embedding = embedding_model.embed_query(question)

    logger.info("Querying pgvector for similar documents")
    with engine.connect() as conn:
        result = conn.execute(
            text(
                """
                SELECT content
                FROM documents
                ORDER BY embedding <-> :q
                LIMIT :k
                """
            ),
            {"q": query_embedding, "k": k},
        ).fetchall()

    context = "\n\n".join(row[0] for row in result)
    logger.info("Context retrieved successfully")

    return context
