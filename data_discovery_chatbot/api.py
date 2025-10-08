import os
import uuid
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import JSONResponse
from typing import Optional
import shutil
import glob

from pdf_loader import extract_from_pdf
from text_splitter import split_text
from vector_store import upsert_chunks
from rag_engine import ask as rag_ask
from chat_store import get_chat_history
from config import STORAGE_DIR, CHUNK_SIZE, CHUNK_OVERLAP

app = FastAPI(title="RRA Data Discovery Chatbot", version="1.0")

os.makedirs(STORAGE_DIR, exist_ok=True)


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...), title: Optional[str] = Form(None)):
    """
    Upload a PDF, extract text/tables/images, chunk, embed and store in Postgres.
    Returns session info and counts.
    """
    file_uuid = str(uuid.uuid4())
    fname = f"{uuid.uuid4()}_{file.filename}"
    dest = os.path.join(STORAGE_DIR, fname)
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    full_text, page_texts, tables, images_info = extract_from_pdf(dest)
    chunks_meta = []
    chunk_counter = 0

    for p in page_texts:
        chunks = split_text(p["text"], chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
        for c in chunks:
            chunks_meta.append(
                {
                    "title": title or file.filename,
                    "text": c,
                    "page": p["page"],
                    "chunk_id": chunk_counter,
                    "metadata": {"type": "text_page"},
                }
            )
            chunk_counter += 1

    for t in tables:
        table_str = "\n".join([",".join([str(x) for x in row]) for row in t["table"]])
        table_chunks = split_text(
            table_str, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP
        )
        for c in table_chunks:
            chunks_meta.append(
                {
                    "title": title or file.filename,
                    "text": c,
                    "page": t["page"],
                    "chunk_id": chunk_counter,
                    "metadata": {"type": "table"},
                }
            )
            chunk_counter += 1

    for img in images_info:
        if img["ocr_text"].strip():
            img_chunks = split_text(
                img["ocr_text"], chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP
            )
            for c in img_chunks:
                chunks_meta.append(
                    {
                        "title": title or file.filename,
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

    upsert_chunks(dest, chunks_meta, session_id=file_uuid)
    return {
        "status": "ok",
        "file": fname,
        "session_id": file_uuid,
        "chunks_indexed": len(chunks_meta),
    }


@app.post("/process_data_folder")
async def process_data_folder():
    """
    Process all PDF files in the ./data folder, extract, chunk, embed, and store.
    """
    data_dir = "./data"
    pdf_files = glob.glob(os.path.join(data_dir, "*.pdf"))
    results = []
    for pdf_path in pdf_files:
        file_name = os.path.basename(pdf_path)
        full_text, page_texts, tables, images_info = extract_from_pdf(pdf_path)
        chunks_meta = []
        chunk_counter = 0

        for p in page_texts:
            chunks = split_text(p["text"], chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
            for c in chunks:
                chunks_meta.append(
                    {
                        "title": file_name,
                        "text": c,
                        "page": p["page"],
                        "chunk_id": chunk_counter,
                        "metadata": {"type": "text_page"},
                    }
                )
                chunk_counter += 1

        for t in tables:
            table_str = "\n".join(
                [",".join([str(x) for x in row]) for row in t["table"]]
            )
            table_chunks = split_text(
                table_str, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP
            )
            for c in table_chunks:
                chunks_meta.append(
                    {
                        "title": file_name,
                        "text": c,
                        "page": t["page"],
                        "chunk_id": chunk_counter,
                        "metadata": {"type": "table"},
                    }
                )
                chunk_counter += 1

        for img in images_info:
            if img["ocr_text"].strip():
                img_chunks = split_text(
                    img["ocr_text"], chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP
                )
                for c in img_chunks:
                    chunks_meta.append(
                        {
                            "title": file_name,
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

        upsert_chunks(pdf_path, chunks_meta)
        results.append({"file": file_name, "chunks_indexed": len(chunks_meta)})

    return {"status": "ok", "results": results}


@app.post("/ask")
async def ask(question: str = Form(...), session_id: Optional[str] = Form(None)):
    if not session_id:
        session_id = str(uuid.uuid4())
    result = rag_ask(question, session_id=session_id)
    return JSONResponse(
        {
            "session_id": session_id,
            "question": question,
            "answer": result["answer"],
            # "sources": result["sources"],
        }
    )


@app.get("/history/{session_id}")
def history(session_id: str):
    return {"session_id": session_id, "history": get_chat_history(session_id)}

