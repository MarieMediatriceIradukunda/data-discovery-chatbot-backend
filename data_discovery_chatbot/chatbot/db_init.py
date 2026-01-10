# db_init.py
from sqlalchemy import create_engine, text

from ..config import DATABASE_URL, EMBEDDING_DIM

engine = create_engine(DATABASE_URL, future=True)


def init_db():
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))

        conn.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS documents (
                    id SERIAL PRIMARY KEY,
                    title TEXT,
                    content TEXT NOT NULL,
                    embedding VECTOR({EMBEDDING_DIM}),
                    metadata JSONB,
                    source_file TEXT,
                    page INTEGER,
                    chunk_id TEXT UNIQUE,
                    created_at TIMESTAMP DEFAULT now()
                );
                """
            )
        )

        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS chat_history (
                    id SERIAL PRIMARY KEY,
                    session_id UUID,
                    user_message TEXT,
                    bot_response TEXT,
                    username TEXT,
                    title TEXT,
                    created_at TIMESTAMP DEFAULT now()
                );
                """
            )
        )

        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS images (
                    id SERIAL PRIMARY KEY,
                    document_file TEXT,
                    image_path TEXT,
                    ocr_text TEXT,
                    created_at TIMESTAMP DEFAULT now()
                );
                """
            )
        )

        conn.execute(
            text(
                """
                CREATE INDEX IF NOT EXISTS documents_embedding_idx
                ON documents USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100);
                """
            )
        )


if __name__ == "__main__":
    init_db()
    print("✅ Database initialized")
