"""
Central place for all configuration values, loaded from environment variables.
Every other module imports from here instead of reading os.environ directly.
"""

import os

from dotenv import load_dotenv

load_dotenv()


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {name}. "
            f"Copy .env.example to .env and fill it in."
        )
    return value


# --- Supabase ---
SUPABASE_URL = _require_env("SUPABASE_URL")
SUPABASE_SERVICE_KEY = _require_env("SUPABASE_SERVICE_KEY")

# --- Gemini ---
GEMINI_API_KEY = _require_env("GEMINI_API_KEY")
EMBEDDING_MODEL = "models/gemini-embedding-001"
EMBEDDING_DIMENSION = 768
CHAT_MODEL = "models/gemini-flash-latest"

# --- Chunking ---
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", "200"))

# --- Retrieval ---
TOP_K = int(os.environ.get("TOP_K", "5"))

# --- Local ingestion ---
DOCUMENTS_DIR = os.environ.get("DOCUMENTS_DIR", "./documents")

# --- API / CORS ---
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
