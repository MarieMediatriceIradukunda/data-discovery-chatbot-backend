from sqlalchemy import create_engine, text
from config import DATABASE_URL

engine = create_engine(DATABASE_URL, future=True)


def save_chat(session_id: str, user_msg: str, bot_msg: str):
    with engine.begin() as conn:
        conn.execute(
            text(
                """
            INSERT INTO chat_history (session_id, user_message, bot_response)
            VALUES (:sid, :um, :bm)
            """
            ),
            {"sid": session_id, "um": user_msg, "bm": bot_msg},
        )


def get_chat_history(session_id: str, limit: int = 50):
    with engine.connect() as conn:
        res = conn.execute(
            text(
                """
            SELECT user_message, bot_response, created_at
            FROM chat_history
            WHERE session_id = :sid
            ORDER BY created_at ASC
            LIMIT :lim
            """
            ),
            {"sid": session_id, "lim": limit},
        )
        return [
            {"user": r[0], "bot": r[1], "ts": r[2].isoformat()} for r in res.fetchall()
        ]
