import uuid
import traceback
from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .llm import ask_question_with_context, get_llm
from .chat_store import (
    save_chat,
    get_chat_messages, 
    get_chat_sessions,  
)
from ..authentication.auth import get_current_user

router = APIRouter(prefix="/chat", tags=["Chat"])
llm = get_llm()


# ======================
# Request Model
# ======================


class AskRequest(BaseModel):
    question: str
    session_id: Optional[str] = None


# ======================
# Ask Question
# ======================


@router.post("/ask")
async def ask(
    payload: AskRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        username = current_user["username"]
        question = payload.question
        session_id = payload.session_id or str(uuid.uuid4())

        #  ONLY fetch messages for THIS session
        history = get_chat_messages(username=username, session_id=session_id)

        context_text = ""
        for msg in history[-10:]:
            context_text += f"User: {msg['user']}\nBot: {msg['bot']}\n"

        result = ask_question_with_context(
            question=question,
            llm=llm,
            top_k=3,
            context_override=context_text if context_text else None,
        )

        answer = str(result.get("answer", ""))
        title = str(result.get("title", "RRA Assistant"))

        save_chat(
            session_id=session_id,
            user_msg=question,
            bot_msg=answer,
            username=username,
            title=title,
        )

        return {
            "session_id": session_id,
            "title": title,
            "answer": answer,
            "sources": result.get("sources", []),
        }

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


# ======================
#  SESSION-SPECIFIC HISTORY (THIS FIXES YOUR ISSUE)
# ======================


@router.get("/history/{session_id}")
async def chat_history_by_session(
    session_id: str,
    current_user: dict = Depends(get_current_user),
):
    try:
        username = current_user["username"]
        history = get_chat_messages(username=username, session_id=session_id)
        return {"history": history}

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={
                "message": "Failed to fetch chat history",
                "error": str(e),
            },
        )


@router.get("/sessions")
async def chat_sessions(current_user: dict = Depends(get_current_user)):
    return get_chat_sessions(current_user["username"])
