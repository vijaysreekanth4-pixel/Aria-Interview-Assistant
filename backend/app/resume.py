"""Extract plain text from an uploaded resume (PDF, DOCX or TXT)."""
import io

from docx import Document
from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024


def extract_text(filename: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ValueError("Resume file is larger than 5 MB.")
    name = (filename or "").lower()
    if name.endswith(".pdf") or data[:4] == b"%PDF":
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((p.extract_text() or "") for p in reader.pages)
    elif name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        text = "\n".join(p.text for p in doc.paragraphs)
    else:
        text = data.decode("utf-8", errors="ignore")
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(text) < 40:
        raise ValueError("Couldn't read text from this resume. If it's a scanned PDF, paste the text instead.")
    return text[:30000]
