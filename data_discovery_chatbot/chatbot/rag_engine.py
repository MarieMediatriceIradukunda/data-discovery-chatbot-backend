# rag_engine.py
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from .llm import get_llm, get_prompt
from .logger import setup_logger
from .retriever import retrieve_context

logger = setup_logger("RAG")


def initialize_rag_pipeline():
    logger.info("Initializing RAG pipeline")

    llm = get_llm()
    prompt = get_prompt()

    def context_step(question: str):
        logger.info("Retrieving context")
        return retrieve_context(question)

    chain = (
        {
            "context": RunnableLambda(context_step),
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
    )

    logger.info("RAG pipeline initialized successfully")
    return chain
