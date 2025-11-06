import os
import uuid
import shutil
import glob
from fastapi import APIRouter, Depends, Query, UploadFile, File, Form
from fastapi.responses import JSONResponse
from typing import Optional

from .pdf_loader import extract_from_pdf, extract_from_all_csvs
from .text_splitter import split_text
from .vector_store import upsert_chunks, check_if_already_embedded
from .rag_engine import ask as rag_ask
from .chat_store import get_chat_history
from ..config import STORAGE_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from ..authentication.auth import get_current_user
from ..authentication.models import Users

router = APIRouter(tags=["Chatbot's APIs"])
os.makedirs(STORAGE_DIR, exist_ok=True)


def process_pdf_file(pdf_path: str, title: Optional[str] = None, ocr: bool = False):
    """
    Extract, split into chunks, and upsert into the vector store.
    Returns a list of chunk metadata.

    Parameters
    ----------
    pdf_path : str
        Path to the PDF file.
    title : str, optional
        Title or name of the document.
    ocr : bool, optional
        Enable OCR extraction for image-based PDFs (slower).
    """
    file_name = os.path.basename(pdf_path)

    # --- Step 1: Extract content (text, tables, images) ---
    full_text, page_texts, tables, images_info = extract_from_pdf(pdf_path, ocr=ocr)

    chunks_meta = []
    chunk_counter = 0

    # --- Step 2: Split normal text pages ---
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

    # --- Step 3: Split table content ---
    for t in tables:
        table_str = "\n".join(
            [
                ",".join([str(x) if x is not None else "" for x in row])
                for row in t["table"]
            ]
        )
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

    # --- Step 4: Split OCR image content (if available) ---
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

    # --- Step 5: Upsert embeddings (only if not already stored) ---
    if not check_if_already_embedded(pdf_path):
        upsert_chunks(pdf_path, chunks_meta)
    else:
        print(f"[INFO] Skipping re-embedding: {file_name} already processed.")

    return chunks_meta


@router.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    user: Users = Depends(get_current_user),
    title: Optional[str] = Form(None),
    ocr: bool = Form(False),
):
    """
    Upload a PDF, extract text/tables/images, chunk, embed and store in Postgres.
    You can enable OCR (for scanned PDFs) by setting ocr=True.
    """
    fname = f"{uuid.uuid4()}_{file.filename}"
    dest = os.path.join(STORAGE_DIR, fname)

    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Process the PDF (OCR optional)
    chunks_meta = process_pdf_file(dest, title=title, ocr=ocr)

    return {
        "status": "ok",
        "file": fname,
        "chunks_indexed": len(chunks_meta),
        "ocr_enabled": ocr,
    }


@router.post("/process_data_folder")
async def process_data_folder(user: Users = Depends(get_current_user)):
    """
    Process all PDF and CSV/Excel files in the ./data folder:
    - Extract text, tables, and OCR (for PDFs)
    - Extract tabular data (for CSV/XLSX)
    - Embed and store everything in PostgreSQL (pgvector)
    """
    data_dir = "./data"

    # --- Collect all files ---
    pdf_files = glob.glob(os.path.join(data_dir, "*.pdf"))
    csv_files = glob.glob(os.path.join(data_dir, "*.csv"))
    xlsx_files = glob.glob(os.path.join(data_dir, "*.xlsx"))

    results = []

    # --- Process PDFs ---
    for pdf_path in pdf_files:
        try:
            print(f"[INFO] Processing PDF: {pdf_path}")
            file_name = os.path.basename(pdf_path)
            chunks_meta = process_pdf_file(pdf_path, title=file_name, ocr=True)
            results.append({"file": file_name, "chunks_indexed": len(chunks_meta)})
        except Exception as e:
            print(f"[ERROR] Failed to process PDF {pdf_path}: {e}")
            results.append({"file": pdf_path, "error": str(e)})

    # --- Process CSVs ---
    for csv_path in csv_files:
        try:
            print(f"[INFO] Processing CSV: {csv_path}")
            csv_text = extract_from_all_csvs(csv_path)
            chunks = split_text(csv_text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)

            chunks_meta = []
            for i, c in enumerate(chunks):
                chunks_meta.append(
                    {
                        "title": os.path.basename(csv_path),
                        "text": c,
                        "page": None,
                        "chunk_id": i,
                        "metadata": {"type": "csv_table"},
                    }
                )

            upsert_chunks(csv_path, chunks_meta)
            results.append(
                {"file": os.path.basename(csv_path), "chunks_indexed": len(chunks_meta)}
            )
        except Exception as e:
            print(f"[ERROR] Failed to process CSV {csv_path}: {e}")
            results.append({"file": csv_path, "error": str(e)})

    # --- Process Excel files ---
    for xlsx_path in xlsx_files:
        try:
            print(f"[INFO] Processing Excel: {xlsx_path}")
            csv_text = extract_from_all_csvs(xlsx_path)
            chunks = split_text(csv_text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)

            chunks_meta = []
            for i, c in enumerate(chunks):
                chunks_meta.append(
                    {
                        "title": os.path.basename(xlsx_path),
                        "text": c,
                        "page": None,
                        "chunk_id": i,
                        "metadata": {"type": "excel_table"},
                    }
                )

            upsert_chunks(xlsx_path, chunks_meta)
            results.append(
                {
                    "file": os.path.basename(xlsx_path),
                    "chunks_indexed": len(chunks_meta),
                }
            )
        except Exception as e:
            print(f"[ERROR] Failed to process Excel {xlsx_path}: {e}")
            results.append({"file": xlsx_path, "error": str(e)})

    return {"status": "ok", "results": results}


# @router.post("/process_data_folder")
# async def process_data_folder(user: Users = Depends(get_current_user)):
#     """
#     Process all PDF files in the ./data folder, extract, chunk, embed, and store.
#     """
#     data_dir = "./data"
#     pdf_files = glob.glob(os.path.join(data_dir, "*.pdf"))
#     csv_files = glob.glob(os.path.join(data_dir, "*.csv")) + glob.glob(os.path.join(data_dir, "*.xlsx"))
#     results = []

#     for pdf_path in pdf_files:
#         file_name = os.path.basename(pdf_path)
#         chunks_meta = process_pdf_file(pdf_path)
#         results.append({"file": file_name, "chunks_indexed": len(chunks_meta)})
#     for csv_path in csv_files:
#         print(f"[INFO] Processing CSV: {csv_path}")
#         csv_text = extract_from_all_csvs(csv_path)
#         chunks = split_text(csv_text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)

#         chunks_meta = []
#         for i, c in enumerate(chunks):
#             chunks_meta.append(
#                 {
#                     "title": os.path.basename(csv_path),
#                     "text": c,
#                     "page": None,
#                     "chunk_id": i,
#                     "metadata": {"type": "csv_table"},
#                 }
#             )
#     upsert_chunks(csv_path, chunks_meta)
#     results.append({"file": os.path.basename(csv_path), "chunks_indexed": len(chunks_meta)})
#     return {"status": "ok", "results": results}


@router.post("/ask")
async def ask_question(
    question: str = Form(...),
    session_id: Optional[str] = Form(None),
    user: Users = Depends(get_current_user),
):
    """
    Ask a question against the embedded document knowledge base.
    Uses RAG to retrieve context and generate an answer.
    """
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
def history(user: Users = Depends(get_current_user)):
    """
    Retrieve chat history for the current user.
    """
    return {"history": get_chat_history(username=user["username"])}
