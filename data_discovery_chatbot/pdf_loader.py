import os, io, json
from PIL import Image
import pdfplumber
import fitz  
import pytesseract
from config import IMAGES_DIR, STORAGE_DIR

os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(STORAGE_DIR, exist_ok=True)


def extract_from_pdf(pdf_path: str):
    """
    Returns:
      - full_text (str): concatenated text
      - page_texts (list of dict): [{'page': int, 'text': "..."}]
      - tables (list of dict): [{'page': int, 'table': [[r1], [r2], ...]}]
      - images_info (list of dict): [{'page': int, 'image_path': "...", 'ocr_text': "..."}]
    """
    page_texts = []
    tables = []
    images_info = []
    text_pieces = []

    # text + table extraction
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            txt = page.extract_text() or ""
            if txt.strip():
                page_texts.append({"page": i, "text": txt})
                text_pieces.append(txt)

            # tables: list of 2D arrays
            for t in page.extract_tables():
                tables.append({"page": i, "table": t})

    # images + OCR using PyMuPDF
    doc = fitz.open(pdf_path)
    for i in range(len(doc)):
        page = doc[i]
        images = page.get_images(full=True)
        for img_idx, img in enumerate(images):
            xref = img[0]
            base_image = doc.extract_image(xref)
            img_bytes = base_image["image"]
            pil_img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
            image_filename = f"{os.path.splitext(os.path.basename(pdf_path))[0]}_p{i}_img{img_idx}.png"
            image_path = os.path.join(IMAGES_DIR, image_filename)
            pil_img.save(image_path)
            # OCR
            try:
                ocr_text = pytesseract.image_to_string(pil_img)
            except Exception:
                ocr_text = ""
            if ocr_text.strip():
                text_pieces.append(ocr_text)
            images_info.append(
                {"page": i, "image_path": image_path, "ocr_text": ocr_text}
            )

    full_text = "\n\n".join(text_pieces)
    return full_text, page_texts, tables, images_info
