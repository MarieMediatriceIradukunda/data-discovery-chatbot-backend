# query.py
from .rag_engine import initialize_rag_pipeline

rag_chain = initialize_rag_pipeline()


def ask(question: str):
    return rag_chain.invoke(question)
