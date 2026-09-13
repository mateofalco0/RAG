"""
Thin wrapper around the Gemini API: turning text into embeddings, and
turning a prompt into a generated answer. No framework in between —
just the official google-generativeai SDK.
"""

import google.generativeai as genai

from app.config import CHAT_MODEL, EMBEDDING_DIMENSION, EMBEDDING_MODEL, GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)


def embed_document(text: str) -> list[float]:
    """Embed a chunk that will be stored for later retrieval."""
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=text,
        task_type="retrieval_document",
        output_dimensionality=EMBEDDING_DIMENSION,
    )
    return result["embedding"]


def embed_query(text: str) -> list[float]:
    """Embed a user question before searching for similar chunks.

    Gemini uses a different task_type for queries vs. documents because
    it trains slightly different vector representations for each role,
    which improves retrieval quality.
    """
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=text,
        task_type="retrieval_query",
        output_dimensionality=EMBEDDING_DIMENSION,
    )
    return result["embedding"]


def generate_answer(prompt: str) -> str:
    """Send the final prompt (question + retrieved context) to the chat model."""
    model = genai.GenerativeModel(CHAT_MODEL)
    response = model.generate_content(prompt)
    return response.text
