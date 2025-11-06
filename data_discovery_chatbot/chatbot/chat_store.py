from sqlalchemy import create_engine, text
from .llm_wrapper import generate_chat_title_ollama

from ..config import DATABASE_URL

engine = create_engine(DATABASE_URL, future=True)


def save_chat(session_id: str, user_msg: str, bot_msg: str, username: str,title: str = None):
    with engine.begin() as conn:
        result = conn.execute(
            text("SELECT title FROM chat_history WHERE session_id = :sid LIMIT 1"),
            {"sid": session_id},
        ).fetchone()

        if result is None or not result[0]:
            title = generate_chat_title_ollama(user_msg)
        else:
            title = result[0]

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


# def save_chat(session_id: str, user_msg: str, bot_msg: str, username: str):
#     with engine.begin() as conn:
#         conn.execute(
#             text(
#                 """
#             INSERT INTO chat_history (session_id, user_message, bot_response, username)
#             VALUES (:sid, :um, :bm, :username)
#             """
#             ),
#             {"sid": session_id, "um": user_msg, "bm": bot_msg, "username": username},
#         )


def get_chat_history(username: str, limit: int = 100):
    with engine.connect() as conn:
        res = conn.execute(
            text(
                """
            SELECT user_message, bot_response,title, created_at
            FROM chat_history
            WHERE username = :username
            ORDER BY created_at ASC
            LIMIT :lim
            """
            ),
            {"username": username, "lim": limit},
        )
        return [
            {"user": r[0], "bot": r[1],"title":r[2], "ts": r[3].isoformat()} for r in res.fetchall()
        ]
