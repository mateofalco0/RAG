"""
Entry point 1: scan the local documents folder, chunk each PDF/Markdown
file, embed the chunks, and upload them to Supabase.

Usage:
    python ingest.py
"""

from pathlib import Path

from app.config import DOCUMENTS_DIR
from app.embeddings import embed_document
from app.loaders import compute_file_hash, load_file_chunks
from app.vectorstore import get_ingested_file_hash, replace_document_chunks

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".markdown"}


def ingest_file(path: Path) -> None:
    file_bytes = path.read_bytes()
    file_hash = compute_file_hash(file_bytes)

    existing_hash = get_ingested_file_hash(path.name)
    if existing_hash == file_hash:
        print(f"[skip]     {path.name} (unchanged)")
        return

    action = "update" if existing_hash else "insert"
    print(f"[{action:>6}]  {path.name}")

    chunks = load_file_chunks(path)
    if not chunks:
        print(f"           -> no extractable text found, skipping")
        return

    rows = []
    for chunk in chunks:
        embedding = embed_document(chunk["content"])
        rows.append(
            {
                "content": chunk["content"],
                "metadata": chunk["metadata"],
                "embedding": embedding,
            }
        )

    replace_document_chunks(path.name, file_hash, rows)
    print(f"           -> {len(rows)} chunks stored")


def main() -> None:
    documents_dir = Path(DOCUMENTS_DIR)
    if not documents_dir.exists():
        raise SystemExit(f"Documents directory not found: {documents_dir}")

    files = [
        path
        for path in sorted(documents_dir.iterdir())
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    if not files:
        print(f"No supported files (.pdf, .md) found in {documents_dir}")
        return

    for path in files:
        ingest_file(path)

    print("\nDone.")


if __name__ == "__main__":
    main()
