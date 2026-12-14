"""
Text extraction module (ai.extract)
Provides:
    extract_text_from_pdf(file_path, min_chars=10, lang='ara+eng')
    extract_text_from_docx(file_path)
    extract_text_from_image(file_path, lang='ara+eng')
    extract_text(file_path, lang='ara+eng')
"""
from app.services.text_extraction import (
    extract_text,
    extract_text_from_pdf,
    extract_text_from_docx,
    extract_text_from_image,
    TextExtractor,
)

__all__ = [
    'extract_text',
    'extract_text_from_pdf',
    'extract_text_from_docx',
    'extract_text_from_image',
    'TextExtractor',
]

