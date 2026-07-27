"""
File parser: extracts plain text from uploaded evidence files so the
evidence_parser.py confidence heuristics and scoring_engine.py can operate
on file-backed evidence exactly as they do on typed text.

OCR stack (no system binaries required):
  - EasyOCR  — deep-learning OCR for images and scanned PDFs
  - PyMuPDF  — renders PDF pages to images (no Poppler needed)
  - pdfminer.six — fast text-layer extraction for digital PDFs
  - python-docx  — DOCX paragraph/table extraction

Supported formats:
  PDF  → pdfminer text layer first; if too thin, PyMuPDF renders pages
          and EasyOCR reads them
  DOCX → python-docx paragraph + table join
  JPG/PNG/BMP/TIFF/WEBP → EasyOCR directly
  TXT  → plain UTF-8 decode

EasyOCR loads a ~100 MB model on first call and caches it; subsequent
calls on the same worker are fast.
"""

import io
import os
import numpy as np
from typing import Optional

# ──────────────────────────────────────────────────────────── EasyOCR ──
# Singleton reader — initialised once per process to avoid model reloads.
_ocr_reader = None


def _get_ocr_reader():
    global _ocr_reader
    if _ocr_reader is None:
        try:
            import easyocr
            # gpu=False keeps it CPU-only; set True if you have CUDA
            _ocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
            print("[file_parser] EasyOCR model loaded")
        except Exception as exc:
            print(f"[file_parser] EasyOCR unavailable: {exc}")
    return _ocr_reader


def _ocr_image_bytes(img_bytes: bytes) -> str:
    """Run EasyOCR on raw image bytes and return joined text."""
    reader = _get_ocr_reader()
    if reader is None:
        return ""
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        arr = np.array(img)
        results = reader.readtext(arr, detail=0, paragraph=True)
        return "\n".join(r for r in results if r.strip())
    except Exception as exc:
        print(f"[file_parser] EasyOCR image pass failed: {exc}")
        return ""


# ──────────────────────────────────────────────────────────────── PDF ──

def _pdf_text_layer(data: bytes) -> str:
    """Fast text extraction for digitally created PDFs (no OCR needed)."""
    try:
        from pdfminer.high_level import extract_text
        return extract_text(io.BytesIO(data)) or ""
    except Exception as exc:
        print(f"[file_parser] pdfminer failed: {exc}")
        return ""


def _pdf_render_pages(data: bytes) -> list:
    """
    Use PyMuPDF (fitz) to render each PDF page to a PNG bytes object.
    Returns a list of raw PNG bytes, one per page.
    Does NOT require Poppler.
    """
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=data, filetype="pdf")
        pages = []
        for page in doc:
            # 2× zoom for better OCR accuracy
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            pages.append(pix.tobytes("png"))
        doc.close()
        return pages
    except Exception as exc:
        print(f"[file_parser] PyMuPDF render failed: {exc}")
        return []


def _extract_pdf(data: bytes) -> str:
    """
    Strategy:
    1. Try pdfminer text layer (instant, zero ML cost).
    2. If extracted text is sparse (<40 chars) — scanned / image PDF —
       render with PyMuPDF and OCR each page with EasyOCR.
    """
    text = _pdf_text_layer(data)
    if len(text.strip()) >= 40:
        return text

    # Scanned PDF: render pages → OCR
    print("[file_parser] PDF text layer thin, switching to EasyOCR")
    page_images = _pdf_render_pages(data)
    if not page_images:
        return text  # return whatever pdfminer got (may be empty)

    parts = []
    for i, img_bytes in enumerate(page_images):
        page_text = _ocr_image_bytes(img_bytes)
        if page_text.strip():
            parts.append(page_text)

    ocr_result = "\n\n".join(parts)
    return ocr_result if ocr_result.strip() else text


# ─────────────────────────────────────────────────────────────── DOCX ──

def _extract_docx(data: bytes) -> str:
    try:
        from docx import Document
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text.strip())
        return "\n".join(parts)
    except Exception as exc:
        print(f"[file_parser] python-docx failed: {exc}")
        return ""


# ─────────────────────────────────────────────────────────────── Image ─

def _extract_image(data: bytes) -> str:
    """EasyOCR on a raw image (JPG, PNG, BMP, TIFF, WEBP)."""
    return _ocr_image_bytes(data)


# ─────────────────────────────────────────────────── Public contract ───

SUPPORTED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/bmp",
    "image/tiff",
    "image/webp",
    "text/plain",
}

_EXT_MAP = {
    ".pdf":  "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc":  "application/msword",
    ".jpg":  "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png":  "image/png",
    ".bmp":  "image/bmp",
    ".tiff": "image/tiff",
    ".tif":  "image/tiff",
    ".webp": "image/webp",
    ".txt":  "text/plain",
}

IMAGE_TYPES = {
    "image/jpeg", "image/jpg", "image/png",
    "image/bmp", "image/tiff", "image/webp",
}


def guess_content_type(filename: str, declared_ct: Optional[str] = None) -> str:
    """Prefer browser-declared content-type; fall back to extension sniff."""
    if declared_ct and declared_ct in SUPPORTED_TYPES:
        return declared_ct
    ext = os.path.splitext(filename.lower())[1]
    return _EXT_MAP.get(ext, "application/octet-stream")


def extract_text(data: bytes, filename: str,
                 declared_content_type: Optional[str] = None) -> str:
    """
    Main entry point.
    Returns extracted plain text; raises ValueError for unsupported types.
    Never raises on parse errors — returns empty string so the HTTP
    request still succeeds (low-confidence evidence beats a 500).
    """
    ct = guess_content_type(filename, declared_content_type)

    if ct == "application/pdf":
        return _extract_pdf(data)

    if ct in (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ):
        return _extract_docx(data)

    if ct in IMAGE_TYPES:
        return _extract_image(data)

    if ct == "text/plain":
        try:
            return data.decode("utf-8", errors="replace")
        except Exception:
            return ""

    raise ValueError(
        f"Unsupported file type '{ct}' for '{filename}'. "
        f"Accepted: PDF, DOCX, JPG, PNG, BMP, TIFF, WEBP, TXT."
    )
