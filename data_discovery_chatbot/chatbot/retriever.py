# retriever.py
from .vector_store import query_similar
from .logger import setup_logger

logger = setup_logger("Retriever")


def retrieve_context(question: str, k: int = 2) -> str:
    logger.info("Retrieving context from pgvector")
    docs = query_similar(question, k=k)
    return "\n\n".join(docs)
