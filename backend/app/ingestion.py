"""
Shared ingestion logic: given a filename and its raw bytes, decide
whether to skip/insert/update it, chunk it, embed the chunks, and store
them. Used by both ingest.py (CLI, reads from disk) and the
POST /api/documents endpoint (reads from a browser upload) so the two
never drift apart.
"""

from pathlib import Path

from app.embeddings import embed_document
from app.loaders import compute_file_hash, load_markdown_chunks, load_pdf_chunks
from app.vectorstore import get_ingested_file_hash, replace_document_chunks

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".markdown"}


def ingest_file_bytes(filename: str, file_bytes: bytes) -> dict:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {extension}")

    file_hash = compute_file_hash(file_bytes)
    existing_hash = get_ingested_file_hash(filename)

    if existing_hash == file_hash:
        return {"status": "skipped", "source": filename, "chunk_count": 0}

    if extension == ".pdf":
        chunks = load_pdf_chunks(filename, file_bytes)
    else:
        chunks = load_markdown_chunks(filename, file_bytes)

    if not chunks:
        return {"status": "empty", "source": filename, "chunk_count": 0}

    rows = [
        {
            "content": chunk["content"],
            "metadata": chunk["metadata"],
            "embedding": embed_document(chunk["content"]),
        }
        for chunk in chunks
    ]

    replace_document_chunks(filename, file_hash, rows)

    status = "updated" if existing_hash else "inserted"
    return {"status": status, "source": filename, "chunk_count": len(rows)}
