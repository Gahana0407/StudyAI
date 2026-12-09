"""
Document Processing Service for StudyAI
---------------------------------------
Validates uploaded files (PDF, DOCX, TXT), saves them safely to disk,
and extracts clean text using PyPDF2 and python-docx.
"""

import os
from typing import Tuple
from werkzeug.utils import secure_filename
import PyPDF2
import docx

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


class DocumentValidationError(ValueError):
    """Raised when an uploaded file or text input fails validation."""


def is_allowed_extension(filename: str) -> bool:
    """Check whether filename has an allowed extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def get_extension(filename: str) -> str:
    """Return lowercase file extension without dot."""
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text across all pages of a PDF file."""
    pages_text = []
    with open(file_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text = page.extract_text() or ""
            if text.strip():
                pages_text.append(text.strip())
    return "\n\n".join(pages_text).strip()


def extract_text_from_docx(file_path: str) -> str:
    """Extract paragraph and table text from a DOCX file."""
    document = docx.Document(file_path)
    parts = [p.text.strip() for p in document.paragraphs if p.text and p.text.strip()]

    for table in document.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                parts.append(" | ".join(row_cells))

    return "\n\n".join(parts).strip()


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from a plain text file with encoding fallback."""
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            with open(file_path, "r", encoding=encoding) as f:
                return f.read().strip()
        except UnicodeDecodeError:
            continue
    raise DocumentValidationError("Unable to decode TXT file as readable text.")


def process_uploaded_file(
    file_storage, upload_folder: str, material_prefix: str
) -> Tuple[str, str, int, str, str]:
    """
    Validate, save, and extract text from a Flask FileStorage upload.

    Returns:
        (safe_filename, file_type, file_size_bytes, saved_path, extracted_text)
    """
    if not file_storage or not file_storage.filename:
        raise DocumentValidationError("No file was selected for upload.")

    original_name = file_storage.filename
    if not is_allowed_extension(original_name):
        raise DocumentValidationError(
            "Unsupported file type. Please upload a PDF, DOCX, or TXT file."
        )

    safe_name = secure_filename(original_name)
    if not safe_name:
        raise DocumentValidationError("Invalid filename provided.")

    file_type = get_extension(safe_name)
    os.makedirs(upload_folder, exist_ok=True)
    stored_filename = f"{material_prefix}_{safe_name}"
    saved_path = os.path.join(upload_folder, stored_filename)

    file_storage.save(saved_path)
    file_size = os.path.getsize(saved_path)

    if file_size == 0:
        _safe_remove(saved_path)
        raise DocumentValidationError("The uploaded file is empty (0 bytes).")

    if file_size > MAX_FILE_SIZE_BYTES:
        _safe_remove(saved_path)
        raise DocumentValidationError(
            "File exceeds the maximum allowed size of 10 MB."
        )

    try:
        if file_type == "pdf":
            extracted_text = extract_text_from_pdf(saved_path)
        elif file_type == "docx":
            extracted_text = extract_text_from_docx(saved_path)
        else:
            extracted_text = extract_text_from_txt(saved_path)
    except DocumentValidationError:
        _safe_remove(saved_path)
        raise
    except Exception as exc:
        _safe_remove(saved_path)
        raise DocumentValidationError(
            f"Could not extract readable text from {file_type.upper()} file: {exc}"
        ) from exc

    if not extracted_text or len(extracted_text.strip()) < 20:
        _safe_remove(saved_path)
        raise DocumentValidationError(
            "No meaningful text could be extracted from this document. "
            "If this is a scanned image PDF, please paste the text directly."
        )

    return safe_name, file_type, file_size, saved_path, extracted_text


def _safe_remove(path: str) -> None:
    """Remove a file safely if it exists."""
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        pass
