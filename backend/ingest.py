"""
Entry point 1: scan the local documents folder, chunk each PDF/Markdown
file, embed the chunks, and upload them to Supabase.

Usage:
    python ingest.py
"""

from pathlib import Path

from app.config import DOCUMENTS_DIR
from app.ingestion import SUPPORTED_EXTENSIONS, ingest_file_bytes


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
        result = ingest_file_bytes(path.name, path.read_bytes())
        if result["status"] == "skipped":
            print(f"[skip]     {result['source']} (unchanged)")
        elif result["status"] == "empty":
            print(f"[empty]    {result['source']} -> no extractable text found")
        else:
            print(f"[{result['status']:>8}]  {result['source']} -> {result['chunk_count']} chunks stored")

    print("\nDone.")


if __name__ == "__main__":
    main()
