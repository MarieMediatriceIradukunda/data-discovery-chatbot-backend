from sqlalchemy import create_engine, text
from ..config import DATABASE_URL
from .logger import setup_logger

logger = setup_logger("ChatStore")
engine = create_engine(DATABASE_URL, future=True)


def save_chat(session_id, user_msg, bot_msg, username, title=None):
    """
    Save a single Q&A pair inside a session.
    Title is set ONLY once (first message of session).
    """
    with engine.begin() as conn:
        if title is None:
            existing = conn.execute(
                text(
                    """
                    SELECT title
                    FROM chat_history
                    WHERE session_id = :sid
                    LIMIT 1
                """
                ),
                {"sid": session_id},
            ).fetchone()

            if existing is None:
                title = user_msg[:60]
            else:
                title = existing[0]

        conn.execute(
            text(
                """
                INSERT INTO chat_history
                (session_id, user_message, bot_response, username, title)
                VALUES (:sid, :um, :bm, :u, :t)
            """
            ),
            {
                "sid": session_id,
                "um": user_msg,
                "bm": bot_msg,
                "u": username,
                "t": title,
            },
        )


def get_chat_messages(username: str, session_id: str):
    """
    Return messages ONLY for one session
    """
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT user_message, bot_response
                FROM chat_history
                WHERE username = :u
                  AND session_id = :sid
                ORDER BY created_at ASC
            """
            ),
            {"u": username, "sid": session_id},
        ).fetchall()

    return [{"user": r[0], "bot": r[1]} for r in rows]


def get_chat_sessions(username: str):
    """
    Sidebar: list of chats (sessions)
    """
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT session_id,
                       MAX(title) AS title,
                       MAX(created_at) AS last_ts
                FROM chat_history
                WHERE username = :u
                GROUP BY session_id
                ORDER BY last_ts DESC
            """
            ),
            {"u": username},
        ).fetchall()

    return [
        {
            "session_id": r[0],
            "title": r[1],
            "last_ts": r[2].isoformat(),
        }
        for r in rows
    ]
