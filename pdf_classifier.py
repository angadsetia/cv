"""
pdf_classifier.py

Determines whether a PDF is digital-native (embedded text) or scanned (image-only).
Uses pymupdf (fitz) to sample text content across pages.
"""

import fitz  # pymupdf
from utils.logger import get_logger
import config

logger = get_logger(__name__)


def classify_pdf(pdf_path: str) -> str:
    """
    Returns "digital" if the PDF has embedded text, "scanned" otherwise.

    Strategy: sum the character count across all pages. Digital PDFs will have
    hundreds to thousands of characters per page; scanned ones will have near zero
    because the content is stored as images, not text.
    """
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        logger.error(f"Failed to open PDF: {e}")
        raise

    total_chars = 0
    page_count = len(doc)

    for page_num, page in enumerate(doc):
        text = page.get_text().strip()
        total_chars += len(text)
        logger.debug(f"  Page {page_num + 1}: {len(text)} chars extracted")

    doc.close()

    # Normalise by page count to avoid bias from very long documents
    avg_chars_per_page = total_chars / max(page_count, 1)
    logger.debug(f"  Average chars/page: {avg_chars_per_page:.1f} (threshold: {config.MIN_CHARS_DIGITAL})")

    pdf_type = "digital" if avg_chars_per_page >= config.MIN_CHARS_DIGITAL else "scanned"
    logger.info(f"PDF classified as: {pdf_type} (avg {avg_chars_per_page:.0f} chars/page)")
    return pdf_type


def get_page_count(pdf_path: str) -> int:
    doc = fitz.open(pdf_path)
    count = len(doc)
    doc.close()
    return count


def get_page_images(pdf_path: str, dpi: int = 200) -> list:
    """
    Renders each page of the PDF to a PIL Image at the given DPI.
    Used by the OCR extractor for scanned PDFs.
    """
    from PIL import Image
    import io

    doc = fitz.open(pdf_path)
    images = []
    mat = fitz.Matrix(dpi / 72, dpi / 72)  # 72 is the base PDF DPI

    for page in doc:
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_bytes = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_bytes))
        images.append(img)

    doc.close()
    logger.info(f"Rendered {len(images)} page(s) at {dpi} DPI")
    return images
