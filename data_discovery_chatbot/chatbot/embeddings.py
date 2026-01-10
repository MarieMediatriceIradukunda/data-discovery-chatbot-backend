# embeddings.py
from langchain_community.embeddings import HuggingFaceEmbeddings
from ..config import EMBEDDING_MODEL_PATH


def get_embedding_model(device: str = "cpu"):
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL_PATH,
        model_kwargs={"device": device},
    )
