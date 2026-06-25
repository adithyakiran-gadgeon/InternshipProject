import fitz  # PyMuPDF
from docx import Document as DocxDocument
from typing import List
import io


CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def parse_pdf(file_bytes: bytes) -> str:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    text = ""
    for page in doc:
        text += page.get_text()
    return text


def parse_docx(file_bytes: bytes) -> str:
    doc = DocxDocument(io.BytesIO(file_bytes))
    return "\n".join(para.text for para in doc.paragraphs if para.text.strip())


def parse_txt(file_bytes: bytes) -> str:
    return file_bytes.decode("utf-8", errors="ignore")


def extract_text(file_bytes: bytes, file_type: str) -> str:
    ext = file_type.lower()
    if ext in ("pdf", "application/pdf"):
        return parse_pdf(file_bytes)
    elif ext in ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"):
        return parse_docx(file_bytes)
    elif ext in ("txt", "text/plain"):
        return parse_txt(file_bytes)
    raise ValueError(f"Unsupported file type: {file_type}")


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i: i + chunk_size])
        if chunk.strip():
            chunks.append(chunk.strip())
        i += chunk_size - overlap
    return chunks


def process_document(file_bytes: bytes, file_type: str) -> List[str]:
    text = extract_text(file_bytes, file_type)
    return chunk_text(text)