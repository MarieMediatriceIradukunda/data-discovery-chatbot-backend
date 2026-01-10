# cleaner.py
from langchain_core.documents import Document


def clean_docs(docs: list[Document]) -> str:
    """
    Clean loaded documents by removing empty/garbage pages
    and joining useful text into one string.
    """
    cleaned = []

    for d in docs:
        text = d.page_content.strip()
        if len(text) > 20:
            cleaned.append(text)

    return "\n\n".join(cleaned)
