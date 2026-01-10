# api.py
from fastapi import FastAPI, Query
from rag_engine import initialize_rag_pipeline
from logger import setup_logger

logger = setup_logger("API")

app = FastAPI(title="RRA Data Discovery Assistant")

logger.info("Starting application")
rag_chain = initialize_rag_pipeline()


@app.get("/ask")
def ask_question(
    query: str = Query(..., description="User question for RRA data discovery Assistant")
):
    logger.info(f"Received question: {query}")

    try:
        response = rag_chain.invoke(query)
        logger.info("LLM response generated successfully")
        return {"answer": response}
    except Exception as e:
        logger.error(f"Pipeline failed: {str(e)}")
        return {"answer": "Internal error occurred"}
