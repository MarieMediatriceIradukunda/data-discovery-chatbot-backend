import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
EMBEDDING_MODEL_PATH = os.getenv("EMBEDDING_MODEL_PATH")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP"))
STORAGE_DIR = os.getenv("STORAGE_DIR")
IMAGES_DIR = os.path.join(STORAGE_DIR)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")
