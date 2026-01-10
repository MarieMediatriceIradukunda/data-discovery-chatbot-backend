import os
from langchain_community.document_loaders import PyPDFLoader


def load_pdfs_from_directory(pdf_dir: str):
    """
    Loads all PDF files from a directory (including subfolders)
    and returns a list of LangChain document objects.
    """

    documents = []

    for root, dirs, files in os.walk(pdf_dir):
        for file in files:
            if file.lower().endswith(".pdf"):
                pdf_path = os.path.join(root, file)
                loader = PyPDFLoader(pdf_path)
                pdf_docs = loader.load()
                documents.extend(pdf_docs)

    return documents
