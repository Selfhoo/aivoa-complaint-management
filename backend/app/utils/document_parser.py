"""
Text extraction for uploaded complaint documents.

Supports the formats shown in the reference UI: PDF, DOCX, TXT, EML.
This is intentionally simple - the brief explicitly says production-grade
OCR/document parsing is not required. Scanned/image-only PDFs will not
yield text; that's a documented limitation, not a bug.
"""
from __future__ import annotations

import email
from email import policy
from io import BytesIO


class UnsupportedFileType(ValueError):
    pass


def extract_text(filename: str, content: bytes) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext == "txt":
        return _decode(content)
    if ext == "pdf":
        return _extract_pdf(content)
    if ext == "docx":
        return _extract_docx(content)
    if ext == "eml":
        return _extract_eml(content)

    raise UnsupportedFileType(
        f"Unsupported file type '.{ext}'. Supported formats: PDF, DOCX, TXT, EML."
    )


def _decode(content: bytes) -> str:
    return content.decode("utf-8", errors="ignore").strip()


def _extract_pdf(content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages).strip()
    if not text:
        raise ValueError(
            "No extractable text found in this PDF. If it's a scanned image, "
            "paste the complaint text directly instead (OCR is out of scope)."
        )
    return text


def _extract_docx(content: bytes) -> str:
    import docx

    document = docx.Document(BytesIO(content))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    # Also sweep any text sitting in tables (common in complaint report templates)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    paragraphs.append(cell.text.strip())
    return "\n".join(paragraphs).strip()


def _extract_eml(content: bytes) -> str:
    msg = email.message_from_bytes(content, policy=policy.default)
    subject = msg.get("subject", "")
    sender = msg.get("from", "")
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body = part.get_content()
                break
        if not body:
            for part in msg.walk():
                if part.get_content_type() == "text/html":
                    body = part.get_content()
                    break
    else:
        body = msg.get_content()

    header = f"Subject: {subject}\nFrom: {sender}\n\n" if subject or sender else ""
    return (header + (body or "")).strip()
