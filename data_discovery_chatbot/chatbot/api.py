import traceback
from uuid import uuid4

from fastapi import APIRouter, Query, Depends
from fastapi.responses import JSONResponse

from .llm import ask_question_with_context, get_llm
from .chat_store import save_chat, get_chat_history
from ..authentication.auth import get_current_user

router = APIRouter()
llm = get_llm()


# -------------------------
# Ask Question Endpoint
# -------------------------
@router.get("/ask")
async def ask(
    query: str = Query(..., min_length=3),
    current_user: dict = Depends(get_current_user),
):
    """
    Ask a question to the RRA Data Discovery Assistant.
    Saves the question + bot response automatically.
    """
    try:
        username = current_user["username"]

        # Use a persistent session per user
        session_id = current_user.get("session_id")
        if not session_id:
            session_id = str(uuid4())
            current_user["session_id"] = session_id

        # 1️⃣ Get answer + title from LLM
        result = ask_question_with_context(
            question=query,
            llm=llm,
            top_k=3,
        )

        answer = str(
            result.get("answer", "I do not have information about this question.")
        )
        title = str(result.get("title", "")) or query[:60]  # fallback short title
        sources = result.get("sources", [])
        if not isinstance(sources, list):
            sources = []

        # 2️⃣ Save chat in database
        save_chat(
            session_id=session_id,
            user_msg=query,
            bot_msg=answer,
            username=username,
            title=title,
        )

        # 3️⃣ Return response
        return JSONResponse(
            status_code=200,
            content={
                "title": title,
                "answer": answer,
                "sources": sources,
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


# -------------------------
# Get Chat History Endpoint
# -------------------------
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
