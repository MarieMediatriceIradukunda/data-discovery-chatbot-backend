# ingestion.py
from pdf_loader import load_pdfs_from_directory
from text_splitter import split_documents
from vector_store import upsert_chunks
from cleaner import clean_docs
import uuid


def index_documents(pdf_dir: str):
    docs = load_pdfs_from_directory(pdf_dir)
    docs = clean_docs(docs)
    chunks = split_documents(docs)

    for i, c in enumerate(chunks):
        c.metadata["chunk_id"] = str(uuid.uuid4())

    upsert_chunks(chunks)
    print(f"✅ Indexed {len(chunks)} chunks")
