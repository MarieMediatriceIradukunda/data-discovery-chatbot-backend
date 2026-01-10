from sqlalchemy import create_engine, text

from ..config import DATABASE_URL
from .logger import setup_logger

logger = setup_logger("ChatStore")
engine = create_engine(DATABASE_URL, future=True)


def save_chat(session_id, user_msg, bot_msg, username, title=None):
    with engine.begin() as conn:
        # If no title exists yet for this session, set first title
        if title is None:
            result = conn.execute(
                text("SELECT title FROM chat_history WHERE session_id = :sid LIMIT 1"),
                {"sid": session_id},
            ).fetchone()
            if result is None or not result[0]:
                title = user_msg[:60]

        conn.execute(
            text(
                """
                INSERT INTO chat_history (session_id, user_message, bot_response, username, title)
                VALUES (:sid, :um, :bm, :username, :title)
                """
            ),
            {
                "sid": session_id,
                "um": user_msg,
                "bm": bot_msg,
                "username": username,
                "title": title,
            },
        )


def get_chat_history(username: str, limit: int = 10, session_id: str | None = None):
    query = """
        SELECT user_message, bot_response, title, created_at
        FROM chat_history
        WHERE username = :u
    """
    params = {"u": username}

    if session_id:
        query += " AND session_id = :sid"
        params["sid"] = session_id

    query += " ORDER BY created_at ASC LIMIT :l"
    params["l"] = limit

    with engine.connect() as conn:
        rows = conn.execute(text(query), params).fetchall()

    return [
        {"user": r[0], "bot": r[1], "title": r[2], "ts": r[3].isoformat()} for r in rows
    ]
