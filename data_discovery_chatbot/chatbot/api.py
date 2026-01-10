import traceback
import uuid

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from ..authentication.auth import get_current_user
from .chat_store import get_chat_history, save_chat
from .llm import ask_question_with_context, get_llm

router = APIRouter()
llm = get_llm()


@router.get("/ask")
async def ask(
    query: str = Query(..., min_length=3),
    current_user: dict = Depends(get_current_user),
    session_id: str | None = None,  # optional session ID
):
    try:
        username = current_user["username"]

        # Generate session ID if not provided
        if not session_id:
            session_id = str(uuid.uuid4())

        # Fetch previous messages for this session (context for follow-ups)
        history = get_chat_history(username=username, limit=10, session_id=session_id)
        context_text = ""
        for msg in history:
            context_text += f"User: {msg['user']}\nBot: {msg['bot']}\n"

        result = ask_question_with_context(
            question=query,
            llm=llm,
            top_k=3,
            context_override=context_text if context_text else None,
        )

        answer = str(result.get("answer", ""))
        title = str(result.get("title", "RRA Assistant Response"))

        save_chat(
            session_id=session_id,
            user_msg=query,
            bot_msg=answer,
            username=username,
            title=title,
        )
        return JSONResponse(
            status_code=200,
            content={
                "session_id": session_id,
                "title": title,
                "answer": answer,
                "sources": result.get("sources", []),
            },
        )

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={
                "title": "System Error",
                "answer": "Internal server error occurred",
                "error": str(e),
            },
        )
