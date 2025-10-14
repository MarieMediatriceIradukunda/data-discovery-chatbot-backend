import os
from tkinter import N
import uuid
from fastapi import APIRouter,Depends, Query, FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse
from typing import Optional
import shutil
import glob

from .pdf_loader import extract_from_pdf
from .text_splitter import split_text
from .vector_store import upsert_chunks
from .rag_engine import ask as rag_ask
from .chat_store import get_chat_history
from config import STORAGE_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from authentication.auth import get_current_user
from authentication.models import Users

router = APIRouter(tags=["Chatbot's APIs"])

os.makedirs(STORAGE_DIR, exist_ok=True)


def process_pdf_file(pdf_path: str, title: Optional[str] = None):
    """
    Extract, split into chunks, and upsert into the vector store.
    Returns chunks_meta list.
    """
    file_name = os.path.basename(pdf_path)
    full_text, page_texts, tables, images_info = extract_from_pdf(pdf_path)
    chunks_meta = []
    chunk_counter = 0

    # Text pages
    for p in page_texts:
        chunks = split_text(p["text"], chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
        for c in chunks:
            chunks_meta.append(
                {
                    "title": title or file_name,
                    "text": c,
                    "page": p["page"],
                    "chunk_id": chunk_counter,
                    "metadata": {"type": "text_page"},
                }
            )
            chunk_counter += 1

    # Tables
    for t in tables:
        table_str = "\n".join([",".join([str(x) for x in row]) for row in t["table"]])
        table_chunks = split_text(
            table_str, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP
        )
        for c in table_chunks:
            chunks_meta.append(
                {
                    "title": title or file_name,
                    "text": c,
                    "page": t["page"],
                    "chunk_id": chunk_counter,
                    "metadata": {"type": "table"},
                }
            )
            chunk_counter += 1

    # OCR images
    for img in images_info:
        if img["ocr_text"].strip():
            img_chunks = split_text(
                img["ocr_text"], chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP
            )
            for c in img_chunks:
                chunks_meta.append(
                    {
                        "title": title or file_name,
                        "text": c,
                        "page": img["page"],
                        "chunk_id": chunk_counter,
                        "metadata": {
                            "type": "ocr_image",
                            "image_path": img["image_path"],
                        },
                    }
                )
                chunk_counter += 1

    # Upsert into vector store
    upsert_chunks(pdf_path, chunks_meta)

    return chunks_meta


@router.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    user: Users = Depends(get_current_user),
    title: Optional[str] = Form(None),
):
    """
    Upload a PDF, extract text/tables/images, chunk, embed and store in Postgres.
    Returns file info and chunk count.
    """
    fname = f"{uuid.uuid4()}_{file.filename}"
    dest = os.path.join(STORAGE_DIR, fname)
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    chunks_meta = process_pdf_file(dest, title=title)

    return {
        "status": "ok",
        "file": fname,
        "chunks_indexed": len(chunks_meta),
    }


@router.post("/process_data_folder")
async def process_data_folder(
    user: Users = Depends(get_current_user),
):
    """
    Process all PDF files in the ./data folder, extract, chunk, embed, and store.
    """
    data_dir = "./data"
    pdf_files = glob.glob(os.path.join(data_dir, "*.pdf"))
    results = []

    for pdf_path in pdf_files:
        file_name = os.path.basename(pdf_path)
        chunks_meta = process_pdf_file(pdf_path)
        results.append({"file": file_name, "chunks_indexed": len(chunks_meta)})

    return {"status": "ok", "results": results}


@router.post("/ask")
async def ask_question(
    question: str = Form(...),
    session_id: Optional[str] = Form(None),
    user: Users = Depends(get_current_user),
):
    if not session_id:
        session_id = str(uuid.uuid4())

    result = rag_ask(question, session_id=session_id, username=user["username"])

    return JSONResponse(
        {
            "session_id": session_id,
            "question": question,
            "answer": result["answer"],
        }
    )


@router.get("/chat-history")
def history(
    user: Users = Depends(get_current_user),
):
    return {"history": get_chat_history(username=user["username"])}
