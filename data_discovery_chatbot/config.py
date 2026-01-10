import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[1]

DATABASE_URL = os.getenv("DATABASE_URL")
EMBEDDING_MODEL_PATH = os.getenv("EMBEDDING_MODEL_PATH")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM"))
CHUNK_SIZE = 800
CHUNK_OVERLAP = 120
STORAGE_DIR = os.getenv("STORAGE_DIR")
IMAGES_DIR = os.path.join(STORAGE_DIR)
OLLAMA_MODEL = "llama3.2:latest"
# OLLAMA_MODEL = "phi3"
# OLLAMA_MODEL = "qwen2.5:3b"
# OLLAMA_MODEL = "llama3:latest"
# OLLAMA_MODEL = "mistral:latest"
SECRET_KEY = os.getenv("SECRET_KEY")
DOMAIN_SERVER = os.getenv("DOMAIN_SERVER")
JWT_HASH_ALGORITHM = os.getenv("JWT_HASH_ALGORITHM")
SECURED_COOKIES_ONLY = os.getenv("SECURED_COOKIES_ONLY") == "yes"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

PDF_DIR = BASE_DIR / "data"
CHROMA_DIR = BASE_DIR / "storage" / "chroma_db"

COLLECTION_NAME = "rra_documents"

EMBEDDING_MODEL = (
    BASE_DIR / "models" / "all-MiniLM-L6-v2"
)
