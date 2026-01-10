from typing import List

from langchain_core.documents import Document


def clean_docs(docs: List[Document]) -> List[Document]:
    cleaned = []
    for d in docs:
        text = (d.page_content or "").strip()
        if len(text) > 30:
            d.page_content = text
            cleaned.append(d)
    return cleaned
