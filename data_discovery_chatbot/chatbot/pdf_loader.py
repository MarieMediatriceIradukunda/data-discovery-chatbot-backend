import os

from langchain_community.document_loaders import PyPDFLoader


def load_pdfs_from_directory(pdf_dir: str):
    documents = []
    for root, _, files in os.walk(pdf_dir):
        for file in files:
            if file.lower().endswith(".pdf"):
                path = os.path.join(root, file)
                loader = PyPDFLoader(path)
                docs = loader.load()
                for d in docs:
                    d.metadata["source"] = file
                documents.extend(docs)
    return documents
