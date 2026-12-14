"""
Text Extraction Engine:
- PDF extraction via PyMuPDF (fitz) with automatic Tesseract OCR fallback
- Word DOCX extraction via python-docx (paragraphs and tables)
- Image OCR extraction via Tesseract (ara+eng)
- Universal extract_text() router with MIME / magic-bytes detection
"""
import io
import os
import shutil
import logging
from pathlib import Path
from typing import Dict, Any, Optional

import fitz  # PyMuPDF
import pytesseract
from PIL import Image
from docx import Document as DocxDocument

logger = logging.getLogger(__name__)

# Configure Tesseract binary path
TESSERACT_PATH = os.environ.get('TESSERACT_CMD') or shutil.which('tesseract') or '/usr/bin/tesseract'
if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

DEFAULT_OCR_LANG = os.environ.get('OCR_LANGUAGES', 'ara+eng')
MIN_TEXT_LAYER_CHARS = 10


# ---------------------------------------------------------------------------
# Standalone Extraction Functions (API requested for AI pipeline)
# ---------------------------------------------------------------------------

def extract_text_from_pdf(file_path: str, min_chars: int = MIN_TEXT_LAYER_CHARS, lang: str = DEFAULT_OCR_LANG) -> str:
    """
    Extract text from a PDF file.
    1. Extracts digital text layer using PyMuPDF (fitz).
    2. If text is empty or < min_chars (scanned/image-only), falls back to
       Tesseract OCR by rendering pages directly with PyMuPDF pixmaps.
    """
    if not os.path.exists(file_path):
        logger.error(f"[PDF Extract] File does not exist: {file_path}")
        return ""

    doc = None
    try:
        doc = fitz.open(file_path)
        page_texts = []

        for page in doc:
            page_texts.append(page.get_text() or '')

        full_digital_text = '\n'.join(page_texts).strip()

        # If digital text layer is present and sufficient, return it
        if len(full_digital_text) >= min_chars:
            logger.info(f"[PDF Extract] Extracted {len(full_digital_text)} chars using PyMuPDF text layer.")
            return full_digital_text

        # Otherwise, fall back to Tesseract OCR directly on PyMuPDF page pixmaps
        logger.info(
            f"[PDF Extract] Digital text layer insufficient ({len(full_digital_text)} chars < {min_chars}). "
            f"Falling back to Tesseract OCR (lang='{lang}')..."
        )
        ocr_blocks = []
        for page_idx in range(len(doc)):
            page = doc.load_page(page_idx)
            # 150 DPI provides high OCR accuracy with rapid processing
            pix = page.get_pixmap(dpi=150)
            img = Image.open(io.BytesIO(pix.tobytes("png")))

            # Run Tesseract with dual Arabic + English support
            try:
                page_ocr = pytesseract.image_to_string(img, lang=lang).strip()
            except Exception as ocr_lang_err:
                # If ara+eng raises error, fallback to eng
                logger.warning(f"[PDF OCR] Primary OCR lang '{lang}' failed: {ocr_lang_err}. Falling back to 'eng'.")
                page_ocr = pytesseract.image_to_string(img, lang='eng').strip()

            if page_ocr:
                ocr_blocks.append(page_ocr)

        combined_ocr_text = '\n\n'.join(ocr_blocks).strip()
        logger.info(f"[PDF Extract] OCR complete. Extracted {len(combined_ocr_text)} characters.")
        return combined_ocr_text

    except Exception as e:
        logger.error(f"[PDF Extract Error] Failed to extract from {file_path}: {e}", exc_info=True)
        return ""
    finally:
        if doc:
            doc.close()


def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text from a Microsoft Word (.docx) document including
    paragraphs, headings, and all structured table cells.
    """
    if not os.path.exists(file_path):
        logger.error(f"[DOCX Extract] File does not exist: {file_path}")
        return ""

    try:
        doc = DocxDocument(file_path)
        blocks = []

        # 1. Paragraphs
        for p in doc.paragraphs:
            txt = p.text.strip()
            if txt:
                blocks.append(txt)

        # 2. Table cells
        for table in doc.tables:
            for row in table.rows:
                row_cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if row_cells:
                    blocks.append(' | '.join(row_cells))

        full_text = '\n\n'.join(blocks).strip()
        logger.info(f"[DOCX Extract] Extracted {len(full_text)} characters using python-docx.")
        return full_text

    except Exception as e:
        logger.error(f"[DOCX Extract Error] Failed to read {file_path}: {e}", exc_info=True)
        return ""


def extract_text_from_image(file_path: str, lang: str = DEFAULT_OCR_LANG) -> str:
    """
    Extract text from an image file (PNG, JPG, TIFF, etc.) using Tesseract OCR.
    """
    if not os.path.exists(file_path):
        logger.error(f"[Image OCR] File does not exist: {file_path}")
        return ""

    try:
        with Image.open(file_path) as img:
            try:
                text = pytesseract.image_to_string(img, lang=lang).strip()
            except Exception as lang_err:
                logger.warning(f"[Image OCR] Primary OCR lang '{lang}' failed: {lang_err}. Retrying with 'eng'.")
                text = pytesseract.image_to_string(img, lang='eng').strip()

            logger.info(f"[Image OCR] Extracted {len(text)} characters from {file_path}.")
            return text
    except Exception as e:
        logger.error(f"[Image OCR Error] Failed to process image {file_path}: {e}", exc_info=True)
        return ""


def extract_text(file_path: str, lang: str = DEFAULT_OCR_LANG) -> str:
    """
    Universal text extractor: detects file format (PDF, DOCX, Image)
    by extension and magic bytes, then invokes the appropriate extractor.
    """
    if not os.path.exists(file_path):
        logger.error(f"[Universal Extract] File not found: {file_path}")
        return ""

    ext = Path(file_path).suffix.lower()

    # Fallback to inspection of magic bytes if extension is missing or generic
    if not ext:
        try:
            with open(file_path, 'rb') as f:
                header = f.read(16)
                if header.startswith(b'%PDF-'):
                    ext = '.pdf'
                elif header.startswith(b'PK\x03\x04'):
                    ext = '.docx'
                elif header.startswith(b'\x89PNG') or header.startswith(b'\xff\xd8'):
                    ext = '.png'
        except Exception as sniff_err:
            logger.warning(f"[Universal Extract] Could not sniff magic bytes: {sniff_err}")

    if ext == '.pdf':
        return extract_text_from_pdf(file_path, lang=lang)
    elif ext in ('.docx', '.doc'):
        return extract_text_from_docx(file_path)
    elif ext in ('.png', '.jpg', '.jpeg', '.tiff', '.tif', '.bmp', '.webp'):
        return extract_text_from_image(file_path, lang=lang)
    else:
        logger.warning(f"[Universal Extract] Unsupported extension '{ext}'. Attempting PDF/DOCX detection...")
        # Try PDF first
        pdf_res = extract_text_from_pdf(file_path, lang=lang)
        if pdf_res:
            return pdf_res
        return extract_text_from_docx(file_path)


# ---------------------------------------------------------------------------
# Object-Oriented TextExtractor Service for Flask Web Application
# ---------------------------------------------------------------------------

class TextExtractor:
    """
    Service class used by Flask routes for document upload,
    detailed metadata extraction, and audit history logging.
    """

    def __init__(self, tesseract_cmd: Optional[str] = None, ocr_lang: str = DEFAULT_OCR_LANG):
        if tesseract_cmd and os.path.exists(tesseract_cmd):
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        self.ocr_lang = ocr_lang

    def extract(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text and metadata.
        Returns:
            {
                'text': str,
                'method': 'pymupdf' | 'tesseract_ocr' | 'python-docx' | 'image_ocr' | 'none' | 'error',
                'page_count': int,
                'error': Optional[str]
            }
        """
        if not os.path.exists(file_path):
            logger.error(f"[TextExtractor] File not found on disk: {file_path}")
            return {
                'text': '',
                'method': 'none',
                'page_count': 0,
                'error': f'File not found: {file_path}'
            }

        ext = Path(file_path).suffix.lower()

        # Sniff magic bytes if file lacks extension
        if not ext:
            try:
                with open(file_path, 'rb') as f:
                    header = f.read(16)
                    if header.startswith(b'%PDF-'):
                        ext = '.pdf'
                    elif header.startswith(b'PK\x03\x04'):
                        ext = '.docx'
                    elif header.startswith(b'\x89PNG') or header.startswith(b'\xff\xd8'):
                        ext = '.png'
            except Exception:
                pass

        if ext == '.pdf':
            return self.extract_pdf(file_path)
        elif ext in ('.docx', '.doc'):
            return self.extract_docx(file_path)
        elif ext in ('.png', '.jpg', '.jpeg', '.tiff', '.bmp'):
            return self.extract_image(file_path)
        else:
            return {
                'text': '',
                'method': 'none',
                'page_count': 0,
                'error': f'Unsupported file format: {ext or "unknown"}'
            }

    def extract_pdf(self, file_path: str) -> Dict[str, Any]:
        doc = None
        try:
            doc = fitz.open(file_path)
            page_count = len(doc)
            raw_text = []

            for page in doc:
                raw_text.append(page.get_text() or '')

            full_text = '\n'.join(raw_text).strip()

            if len(full_text) >= MIN_TEXT_LAYER_CHARS:
                return {
                    'text': full_text,
                    'method': 'pymupdf',
                    'page_count': page_count,
                    'error': None
                }

            # Fall back to OCR
            logger.info(f"PDF text layer too short ({len(full_text)} chars). Executing OCR fallback...")
            return self._ocr_pdf(doc, page_count)

        except Exception as e:
            logger.error(f"PDF extraction error for {file_path}: {e}", exc_info=True)
            return {
                'text': '',
                'method': 'error',
                'page_count': len(doc) if doc else 0,
                'error': str(e)
            }
        finally:
            if doc:
                doc.close()

    def _ocr_pdf(self, doc: fitz.Document, page_count: int) -> Dict[str, Any]:
        ocr_pages = []
        try:
            for page_idx in range(page_count):
                page = doc.load_page(page_idx)
                pix = page.get_pixmap(dpi=150)
                img = Image.open(io.BytesIO(pix.tobytes("png")))

                try:
                    page_text = pytesseract.image_to_string(img, lang=self.ocr_lang).strip()
                except Exception as lang_err:
                    logger.warning(f"OCR with '{self.ocr_lang}' failed ({lang_err}), trying 'eng'...")
                    page_text = pytesseract.image_to_string(img, lang='eng').strip()

                if page_text:
                    ocr_pages.append(page_text)

            combined_ocr = '\n\n'.join(ocr_pages).strip()
            return {
                'text': combined_ocr,
                'method': 'tesseract_ocr',
                'page_count': page_count,
                'error': None if combined_ocr else 'OCR ran but found no text in document'
            }
        except Exception as ocr_err:
            logger.error(f"OCR fallback failed: {ocr_err}", exc_info=True)
            return {
                'text': '',
                'method': 'ocr_error',
                'page_count': page_count,
                'error': str(ocr_err)
            }

    def extract_docx(self, file_path: str) -> Dict[str, Any]:
        try:
            full_text = extract_text_from_docx(file_path)
            word_count = len(full_text.split())
            estimated_pages = max(1, (word_count // 350) + 1)
            return {
                'text': full_text,
                'method': 'python-docx',
                'page_count': estimated_pages,
                'error': None
            }
        except Exception as e:
            logger.error(f"DOCX extraction error for {file_path}: {e}", exc_info=True)
            return {
                'text': '',
                'method': 'error',
                'page_count': 0,
                'error': str(e)
            }

    def extract_image(self, file_path: str) -> Dict[str, Any]:
        try:
            full_text = extract_text_from_image(file_path, lang=self.ocr_lang)
            return {
                'text': full_text,
                'method': 'tesseract_ocr',
                'page_count': 1,
                'error': None if full_text else 'No text recognized in image'
            }
        except Exception as e:
            logger.error(f"Image extraction error for {file_path}: {e}", exc_info=True)
            return {
                'text': '',
                'method': 'error',
                'page_count': 0,
                'error': str(e)
            }
