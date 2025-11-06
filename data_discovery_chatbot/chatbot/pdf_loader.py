# import os, io, json
# from PIL import Image
# import pdfplumber
# import fitz
# import pytesseract
# from ..config import IMAGES_DIR, STORAGE_DIR

# os.makedirs(IMAGES_DIR, exist_ok=True)
# os.makedirs(STORAGE_DIR, exist_ok=True)


# def extract_from_pdf(pdf_path: str):
#     """
#     Returns:
#       - full_text (str): concatenated text
#       - page_texts (list of dict): [{'page': int, 'text': "..."}]
#       - tables (list of dict): [{'page': int, 'table': [[r1], [r2], ...]}]
#       - images_info (list of dict): [{'page': int, 'image_path': "...", 'ocr_text': "..."}]
#     """
#     page_texts = []
#     tables = []
#     images_info = []
#     text_pieces = []

#     # text + table extraction
#     with pdfplumber.open(pdf_path) as pdf:
#         for i, page in enumerate(pdf.pages, start=1):
#             txt = page.extract_text() or ""
#             if txt.strip():
#                 page_texts.append({"page": i, "text": txt})
#                 text_pieces.append(txt)

#             # tables: list of 2D arrays
#             for t in page.extract_tables():
#                 tables.append({"page": i, "table": t})

#     # images + OCR using PyMuPDF
#     doc = fitz.open(pdf_path)
#     for i in range(len(doc)):
#         page = doc[i]
#         images = page.get_images(full=True)
#         for img_idx, img in enumerate(images):
#             xref = img[0]
#             base_image = doc.extract_image(xref)
#             img_bytes = base_image["image"]
#             pil_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
#             image_filename = f"{os.path.splitext(os.path.basename(pdf_path))[0]}_p{i}_img{img_idx}.png"
#             image_path = os.path.join(IMAGES_DIR, image_filename)
#             pil_img.save(image_path)
#             # OCR
#             try:
#                 ocr_text = pytesseract.image_to_string(pil_img)
#             except Exception:
#                 ocr_text = ""
#             if ocr_text.strip():
#                 text_pieces.append(ocr_text)
#             images_info.append(
#                 {"page": i, "image_path": image_path, "ocr_text": ocr_text}
#             )

#     full_text = "\n\n".join(text_pieces)
#     return full_text, page_texts, tables, images_info
import os
import io
from PIL import Image
import pdfplumber
import fitz 
import pytesseract
import pandas as pd
from ..config import IMAGES_DIR, STORAGE_DIR

# Ensure directories exist
os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(STORAGE_DIR, exist_ok=True)


def extract_from_pdf(pdf_path: str, ocr: bool = False):
    """
    Extract text, tables, and (optionally) OCR text from a PDF document.

    Parameters
    ----------
    pdf_path : str
        Path to the PDF file.
    ocr : bool, optional (default=False)
        Enable OCR (text extraction from images). Slower when True.

    Returns
    -------
    full_text : str
        Combined text from content, tables, and optional OCR.
    page_texts : list[dict]
        [{'page': int, 'text': "..."}]
    tables : list[dict]
        [{'page': int, 'table': [[...], [...], ...]}]
    images_info : list[dict]
        [{'page': int, 'image_path': "...", 'ocr_text': "..."}]
    """
    page_texts = []
    tables = []
    images_info = []
    text_pieces = []

    # --- Extract text + tables ---
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            txt = page.extract_text() or ""
            if txt.strip():
                page_texts.append({"page": i, "text": txt})
                text_pieces.append(txt)

            # Extract and safely convert tables to text
            extracted_tables = page.extract_tables()
            for t in extracted_tables:
                if not t:
                    continue
                tables.append({"page": i, "table": t})

                # Handle None and numeric cells safely
                table_text = "\n".join(
                    [
                        " | ".join(
                            [str(cell) if cell is not None else "" for cell in row]
                        )
                        for row in t
                        if any(row)
                    ]
                )
                text_pieces.append(f"Table (page {i}):\n{table_text}")

    # --- OCR extraction (optional, disabled by default) ---
    if ocr:

        doc = fitz.open(pdf_path)
        for i in range(len(doc)):
            page = doc[i]
            for img_idx, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                base_image = doc.extract_image(xref)
                img_bytes = base_image["image"]
                pil_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")

                image_filename = f"{os.path.splitext(os.path.basename(pdf_path))[0]}_p{i}_img{img_idx}.png"
                image_path = os.path.join(IMAGES_DIR, image_filename)
                pil_img.save(image_path)

                try:
                    ocr_text = pytesseract.image_to_string(pil_img)
                except Exception:
                    ocr_text = ""

                if ocr_text.strip():
                    text_pieces.append(f"OCR (page {i}):\n{ocr_text}")

                images_info.append(
                    {"page": i, "image_path": image_path, "ocr_text": ocr_text}
                )

    full_text = "\n\n".join(text_pieces)
    return full_text, page_texts, tables, images_info
import pandas as pd
import os


def extract_from_all_csvs(folder_path: str):
    """
    Read all CSV (and Excel) files in a folder and combine their content
    into a single readable text string for embedding or LLM context.

    Parameters
    ----------
    folder_path : str
        Path to the directory containing CSV or Excel files.

    Returns
    -------
    str
        Combined readable text representation of all datasets.
    """
    all_texts = []

    for file_name in os.listdir(folder_path):
        if file_name.endswith(".csv") or file_name.endswith((".xls", ".xlsx")):
            file_path = os.path.join(folder_path, file_name)
            try:
                if file_name.endswith(".csv"):
                    df = pd.read_csv(file_path)
                else:
                    df = pd.read_excel(file_path)

                # Add file context (table name)
                text_lines = [
                    f"[TABLE: {file_name.replace('.csv','').replace('.xlsx','')}]"
                ]

                for _, row in df.iterrows():
                    row_str = ", ".join([f"{col}: {val}" for col, val in row.items()])
                    text_lines.append(row_str)

                all_texts.append("\n".join(text_lines))

            except Exception as e:
                print(f"⚠️ Error processing {file_name}: {e}")

    return "\n\n".join(all_texts)


# def extract_from_csv(csv_path: str):
#     """
#     Read CSV (or Excel) and convert it into a readable text format for embedding.
#     """
#     try:
#         df = pd.read_csv(csv_path)
#     except Exception:
#         df = pd.read_excel(csv_path)

#     text_lines = []
#     for _, row in df.iterrows():
#         row_str = ", ".join([f"{col}: {val}" for col, val in row.items()])
#         text_lines.append(row_str)

#     full_text = "\n".join(text_lines)
#     return full_text
