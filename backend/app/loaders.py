"""
Turn a raw file (PDF or Markdown) into a list of chunk records ready to
be embedded and stored. Each record carries the metadata required for
citations: source filename, chunk index, and page number (PDFs only).
"""

import hashlib
from pathlib import Path
from typing import TypedDict

from pypdf import PdfReader

from app.chunking import split_text
from app.config import CHUNK_OVERLAP, CHUNK_SIZE


class ChunkRecord(TypedDict):
    content: str
    metadata: dict


def compute_file_hash(file_bytes: bytes) -> str:
    """Fingerprint of a file's content, used to detect changes for idempotent ingestion."""
    return hashlib.sha256(file_bytes).hexdigest()


def load_markdown_chunks(filename: str, file_bytes: bytes) -> list[ChunkRecord]:
    text = file_bytes.decode("utf-8")
    pieces = split_text(text, CHUNK_SIZE, CHUNK_OVERLAP)

    return [
        ChunkRecord(
            content=piece,
            metadata={"source": filename, "chunk_index": index, "page": None},
        )
        for index, piece in enumerate(pieces)
    ]


def load_pdf_chunks(filename: str, file_bytes: bytes) -> list[ChunkRecord]:
    reader = PdfReader(file_bytes if hasattr(file_bytes, "read") else _bytes_io(file_bytes))

    records: list[ChunkRecord] = []
    chunk_index = 0

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        if not page_text.strip():
            continue

        for piece in split_text(page_text, CHUNK_SIZE, CHUNK_OVERLAP):
            records.append(
                ChunkRecord(
                    content=piece,
                    metadata={"source": filename, "chunk_index": chunk_index, "page": page_number},
                )
            )
            chunk_index += 1

    return records


def load_file_chunks(path: Path) -> list[ChunkRecord]:
    """Load chunks from a file on disk, picking the loader based on extension."""
    file_bytes = path.read_bytes()

    if path.suffix.lower() == ".pdf":
        return load_pdf_chunks(path.name, file_bytes)
    if path.suffix.lower() in (".md", ".markdown"):
        return load_markdown_chunks(path.name, file_bytes)

    raise ValueError(f"Unsupported file type: {path.suffix}")


def _bytes_io(data: bytes):
    import io

    return io.BytesIO(data)
