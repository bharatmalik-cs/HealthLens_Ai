"""
OCR service — extracts raw text from an uploaded prescription/report.

Handles two input kinds:
- Images (jpg/png) — read directly via Pillow, OCR'd with pytesseract.
- PDFs — rendered page-by-page to images via PyMuPDF (no poppler system
  dependency needed, unlike pdf2image), then each page OCR'd and joined.

Returns both the extracted text and an average confidence score, so the
UI can flag low-confidence extractions (common with messy handwriting)
for the user to double-check rather than silently trusting bad OCR.
"""

import io
from dataclasses import dataclass

import fitz  # PyMuPDF
import pytesseract
from PIL import Image


@dataclass
class OcrResult:
    text: str
    confidence: float  # 0-100, average word confidence


def _ocr_image(image: Image.Image) -> OcrResult:
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words = [w for w in data["text"] if w.strip()]
    confidences = [int(c) for c, w in zip(data["conf"], data["text"]) if w.strip() and int(c) >= 0]
    text = " ".join(words)
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    return OcrResult(text=text, confidence=round(avg_confidence, 1))


def run_ocr(file_bytes: bytes, content_type: str) -> OcrResult:
    if content_type == "application/pdf":
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        all_text: list[str] = []
        all_confidences: list[float] = []
        for page in doc:
            pix = page.get_pixmap(dpi=200)
            image = Image.open(io.BytesIO(pix.tobytes("png")))
            result = _ocr_image(image)
            if result.text:
                all_text.append(result.text)
                all_confidences.append(result.confidence)
        doc.close()
        combined_text = "\n".join(all_text)
        avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        return OcrResult(text=combined_text, confidence=round(avg_confidence, 1))

    # Treat anything else as a directly-readable image
    image = Image.open(io.BytesIO(file_bytes))
    return _ocr_image(image)
