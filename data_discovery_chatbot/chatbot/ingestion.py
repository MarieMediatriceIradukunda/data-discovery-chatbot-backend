from .pdf_loader import load_pdfs_from_directory
from .cleaner import clean_docs
from .text_splitter import split_documents
from .vector_store import upsert_chunks
from .logger import setup_logger

logger = setup_logger("Ingestion")


def index_documents(pdf_dir: str):
    docs = load_pdfs_from_directory(pdf_dir)
    docs = clean_docs(docs)
    chunks = split_documents(docs)
    upsert_chunks(chunks)
    logger.info(f"Indexed {len(chunks)} chunks")
