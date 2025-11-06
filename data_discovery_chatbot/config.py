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
SECRET_KEY = os.getenv("SECRET_KEY")
DOMAIN_SERVER = os.getenv("DOMAIN_SERVER")
JWT_HASH_ALGORITHM = os.getenv("JWT_HASH_ALGORITHM")
SECURED_COOKIES_ONLY = os.getenv("SECURED_COOKIES_ONLY") == "yes"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

