"""
All reads/writes to Supabase live here: inserting chunks with their
embeddings, running similarity search, and the idempotency bookkeeping
(the ingested_files table).
"""

from supabase import Client, create_client

from app.config import SUPABASE_SERVICE_KEY, SUPABASE_URL, TOP_K

_client: Client | None = None


def get_client() -> Client:
    global _client
    if _client is None:
        _client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    return _client


def get_ingested_file_hash(source: str) -> str | None:
    """Return the stored file_hash for a source filename, or None if never ingested."""
    response = (
        get_client()
        .table("ingested_files")
        .select("file_hash")
        .eq("source", source)
        .limit(1)
        .execute()
    )
    if not response.data:
        return None
    return response.data[0]["file_hash"]


def replace_document_chunks(source: str, file_hash: str, chunks: list[dict]) -> None:
    """Delete any existing chunks for this source, then insert the new ones.

    This is what makes ingestion idempotent: re-running ingest on an
    unchanged file is a no-op (caller skips it before reaching here),
    and re-running it on a changed file fully replaces the old chunks.
    """
    client = get_client()

    client.table("documents").delete().eq("metadata->>source", source).execute()

    if chunks:
        client.table("documents").insert(chunks).execute()

    client.table("ingested_files").upsert(
        {"source": source, "file_hash": file_hash, "chunk_count": len(chunks)}
    ).execute()


def delete_document(source: str) -> None:
    client = get_client()
    client.table("documents").delete().eq("metadata->>source", source).execute()
    client.table("ingested_files").delete().eq("source", source).execute()


def list_ingested_files() -> list[dict]:
    response = (
        get_client()
        .table("ingested_files")
        .select("source, chunk_count, ingested_at")
        .order("ingested_at", desc=True)
        .execute()
    )
    return response.data


def search_similar_chunks(query_embedding: list[float], top_k: int = TOP_K) -> list[dict]:
    """Call the match_documents Postgres function via RPC."""
    response = get_client().rpc(
        "match_documents",
        {"query_embedding": query_embedding, "match_count": top_k},
    ).execute()
    return response.data
