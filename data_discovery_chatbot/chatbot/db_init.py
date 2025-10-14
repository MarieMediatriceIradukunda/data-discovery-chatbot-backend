from sqlalchemy import create_engine, text
from config import DATABASE_URL, EMBEDDING_DIM

engine = create_engine(DATABASE_URL, future=True)

def init_db():
    with engine.begin() as conn:
        # extension
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))

        # documents
        conn.execute(
            text(
                f"""
        CREATE TABLE IF NOT EXISTS documents (
            id SERIAL PRIMARY KEY,
            title TEXT,
            content TEXT,
            embedding VECTOR({EMBEDDING_DIM}),
            metadata JSONB,
            source_file TEXT,
            page INTEGER,
            chunk_id INTEGER,
            created_at TIMESTAMP DEFAULT now()
        );
        """
            )
        )

        # chat history
        conn.execute(
            text(
                """
        CREATE TABLE IF NOT EXISTS chat_history (
            id SERIAL PRIMARY KEY,
            session_id UUID,
            user_message TEXT,
            bot_response TEXT,
            username TEXT,
            created_at TIMESTAMP DEFAULT now()
        );
        """
            )
        )

        # images info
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

        # create ivfflat index if not exists (if pgvector supports it)
        try:
            conn.execute(
                text(
                    """
            DO $$
            BEGIN
              IF NOT EXISTS (
                SELECT 1 FROM pg_indexes WHERE tablename='documents'
                AND indexname='documents_embedding_idx'
              ) THEN
                EXECUTE 'CREATE INDEX documents_embedding_idx ON documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);';
              END IF;
            END;
            $$;
            """
                )
            )
        except Exception:
            # index creation may fail on some PG versions / without enough data; ignore
            pass


if __name__ == "__main__":
    init_db()
    print("DB initialized")
