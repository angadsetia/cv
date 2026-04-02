"""
ocr_extractor.py

Extracts text and tables from scanned (image-based) PDFs.
Primary engine: PaddleOCR (better table layout awareness)
Fallback engine: Tesseract via pytesseract

Pipeline:
  1. Render each PDF page to an image (via pdf_classifier.get_page_images)
  2. Preprocess the image (deskew, denoise, contrast)
  3. Run OCR to get bounding-box + text pairs
  4. Reconstruct table structure from spatial coordinates
"""

import numpy as np
from PIL import Image
from utils.logger import get_logger
import config

logger = get_logger(__name__)


# ── Public entry point ─────────────────────────────────────────────────────────

def extract_scanned(pdf_path: str) -> list[list[list[str]]]:
    """
    Renders the PDF to images and runs OCR on each page.
    Returns the same format as digital_extractor: list of tables,
    each table is a list of rows, each row is a list of cell strings.
    """
    from ingestion.pdf_classifier import get_page_images

    images = get_page_images(pdf_path, dpi=300)  # higher DPI = better OCR
    all_tables = []

    engine = config.OCR_ENGINE

    for page_num, image in enumerate(images):
        logger.info(f"  OCR processing page {page_num + 1}/{len(images)}...")
        preprocessed = _preprocess_image(image)

        if engine == "paddleocr":
            ocr_result = _run_paddleocr(preprocessed)
        else:
            ocr_result = _run_tesseract(preprocessed)

        if ocr_result:
            table = _reconstruct_table_from_boxes(ocr_result)
            if len(table) >= config.MIN_TABLE_ROWS:
                all_tables.append(table)
                logger.debug(f"  Page {page_num+1}: reconstructed table with {len(table)} rows")

    logger.info(f"OCR complete. Reconstructed {len(all_tables)} table(s)")
    return all_tables


# ── Image preprocessing ────────────────────────────────────────────────────────

def _preprocess_image(image: Image.Image) -> Image.Image:
    """
    Improves OCR accuracy by:
    1. Converting to grayscale
    2. Deskewing (rotating to align text horizontally)
    3. Denoising
    4. Thresholding (binarization)
    """
    try:
        import cv2
    except ImportError:
        logger.warning("opencv-python not installed — skipping image preprocessing")
        return image

    img_array = np.array(image)

    # Convert to grayscale
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array

    # Denoise
    denoised = cv2.fastNlMeansDenoising(gray, h=10)

    # Deskew
    deskewed = _deskew(denoised)

    # Adaptive thresholding — handles uneven lighting in scans
    binary = cv2.adaptiveThreshold(
        deskewed, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=15, C=8
    )

    return Image.fromarray(binary)


def _deskew(gray_array: np.ndarray) -> np.ndarray:
    """
    Detects the skew angle of the page and rotates to correct it.
    Uses the Hough line transform to find dominant line angles.
    """
    try:
        import cv2
    except ImportError:
        return gray_array

    # Edge detection
    edges = cv2.Canny(gray_array, 50, 150, apertureSize=3)

    # Hough line transform
    lines = cv2.HoughLines(edges, 1, np.pi / 180, threshold=100)

    if lines is None:
        return gray_array

    angles = []
    for line in lines:
        rho, theta = line[0]
        # Convert to degrees and normalise to [-45, 45]
        angle = np.degrees(theta) - 90
        if -45 <= angle <= 45:
            angles.append(angle)

    if not angles:
        return gray_array

    median_angle = float(np.median(angles))

    if abs(median_angle) < 0.5:
        return gray_array  # not worth rotating for tiny angles

    logger.debug(f"  Deskewing by {median_angle:.2f} degrees")
    h, w = gray_array.shape
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
    rotated = cv2.warpAffine(gray_array, M, (w, h),
                              flags=cv2.INTER_CUBIC,
                              borderMode=cv2.BORDER_REPLICATE)
    return rotated


# ── OCR Engines ────────────────────────────────────────────────────────────────

def _run_paddleocr(image: Image.Image) -> list[dict]:
    """
    Runs PaddleOCR and returns a list of dicts:
    [{"text": str, "x": float, "y": float, "w": float, "h": float, "conf": float}, ...]
    """
    try:
        from paddleocr import PaddleOCR
    except ImportError:
        logger.error("paddleocr not installed. Run: pip install paddleocr")
        return []

    ocr = PaddleOCR(
        use_angle_cls=True,
        lang=config.OCR_LANG,
        use_gpu=config.OCR_USE_GPU,
        show_log=False,
    )

    img_array = np.array(image)
    result = ocr.ocr(img_array, cls=True)

    parsed = []
    if not result or not result[0]:
        return parsed

    for line in result[0]:
        bbox, (text, conf) = line
        # bbox is [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
        xs = [pt[0] for pt in bbox]
        ys = [pt[1] for pt in bbox]
        parsed.append({
            "text": text.strip(),
            "x": min(xs),
            "y": min(ys),
            "w": max(xs) - min(xs),
            "h": max(ys) - min(ys),
            "conf": conf,
        })

    return parsed


def _run_tesseract(image: Image.Image) -> list[dict]:
    """
    Runs Tesseract via pytesseract and returns bounding-box + text pairs.
    """
    try:
        import pytesseract
        pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
    except ImportError:
        logger.error("pytesseract not installed. Run: pip install pytesseract")
        return []

    data = pytesseract.image_to_data(
        image,
        output_type=pytesseract.Output.DICT,
        config="--psm 6",  # assume a single uniform block of text
    )

    parsed = []
    for i, text in enumerate(data["text"]):
        text = str(text).strip()
        conf = int(data["conf"][i])
        if text and conf > 30:  # filter low-confidence detections
            parsed.append({
                "text": text,
                "x": data["left"][i],
                "y": data["top"][i],
                "w": data["width"][i],
                "h": data["height"][i],
                "conf": conf / 100.0,
            })

    return parsed


# ── Table reconstruction from bounding boxes ───────────────────────────────────

def _reconstruct_table_from_boxes(boxes: list[dict],
                                   row_tolerance: int = 10) -> list[list[str]]:
    """
    Groups OCR bounding boxes into rows by their Y coordinate proximity,
    then sorts each row by X coordinate to recover column order.

    row_tolerance: boxes whose Y centroids are within this many pixels
                   are considered the same row.
    """
    if not boxes:
        return []

    # Compute Y centroid for each box
    for box in boxes:
        box["y_center"] = box["y"] + box["h"] / 2

    # Sort all boxes top-to-bottom
    sorted_boxes = sorted(boxes, key=lambda b: b["y_center"])

    rows = []
    current_row = [sorted_boxes[0]]
    current_y = sorted_boxes[0]["y_center"]

    for box in sorted_boxes[1:]:
        if abs(box["y_center"] - current_y) <= row_tolerance:
            current_row.append(box)
        else:
            # Sort row left-to-right and extract text
            current_row.sort(key=lambda b: b["x"])
            rows.append([b["text"] for b in current_row])
            current_row = [box]
            current_y = box["y_center"]

    # Don't forget the last row
    if current_row:
        current_row.sort(key=lambda b: b["x"])
        rows.append([b["text"] for b in current_row])

    return rows
