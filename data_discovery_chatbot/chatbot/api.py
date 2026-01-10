import uuid
import traceback
from fastapi import APIRouter, Query, Depends
from fastapi.responses import JSONResponse

from .llm import ask_question_with_context, get_llm
from .chat_store import save_chat, get_chat_history
from ..authentication.auth import get_current_user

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

        if not session_id:
            session_id = str(uuid.uuid4())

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


@router.get("/chat/history")
async def chat_history(
    limit: int = Query(100, description="Number of messages to fetch"),
    current_user: dict = Depends(get_current_user),
):
    """
    Retrieve authenticated user's chat history.
    """
    try:
        username = current_user["username"]
        history = get_chat_history(username=username, limit=limit)
        return JSONResponse(status_code=200, content={"history": history})
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={
                "error": str(e),
                "message": "Failed to fetch chat history",
            },
        )
