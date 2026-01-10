from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse
from .llm import get_llm, ask_question_with_context
import traceback

router = APIRouter()
llm = get_llm()


@router.get("/ask")
async def ask(query: str = Query(..., min_length=3)):
    try:
        result = ask_question_with_context(
            question=query,
            llm=llm,
            top_k=3,
        )
        answer = str(result.get("answer", ""))
        title = str(result.get("title", "RRA Assistant Response"))
        sources = result.get("sources", [])

        if not isinstance(sources, list):
            sources = []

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
