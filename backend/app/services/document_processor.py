import re
from pathlib import Path

from pypdf import PdfReader

from app.core.config import get_settings

settings = get_settings()


def clean_text(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_text_from_pdf(file_path: str):
    reader = PdfReader(file_path)
    pages = []
    for page_index, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append({"page_number": page_index, "text": clean_text(text)})
    return pages


def extract_text_from_file(file_path: str, file_type: str):
    file_path_obj = Path(file_path)
    if file_type.lower() == "pdf":
        return extract_text_from_pdf(str(file_path_obj))

    text = file_path_obj.read_text(encoding="utf-8", errors="ignore")
    return [{"page_number": 1, "text": clean_text(text)}]


def chunk_pages(pages: list[dict], chunk_size: int = 600, overlap: int = 120):
    chunks = []
    for page in pages:
        text = page["text"]
        if not text:
            continue
        start = 0
        index = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end]
            if len(chunk_text.strip()) == 0:
                break
            chunks.append({
                "page_number": page["page_number"],
                "content": chunk_text.strip(),
                "chunk_index": index,
            })
            index += 1
            if end == len(text):
                break
            start = max(0, end - overlap)
    return chunks


def parse_documents_for_processing(file_path: str, file_type: str):
    pages = extract_text_from_file(file_path, file_type)
    chunks = chunk_pages(pages, settings.rag_chunk_size, settings.rag_chunk_overlap)
    return chunks
