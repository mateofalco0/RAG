"""
POST /api/chat — the endpoint the React chat window calls.
Same logic as query.py, wrapped as an HTTP route.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.embeddings import embed_query, generate_answer
from app.prompts import build_prompt
from app.vectorstore import search_similar_chunks

router = APIRouter()


class ChatRequest(BaseModel):
    question: str


class Source(BaseModel):
    source: str
    chunk_index: int
    page: int | None = None
    similarity: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]


@router.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="question must not be empty")

    query_embedding = embed_query(question)
    chunks = search_similar_chunks(query_embedding)

    if not chunks:
        return ChatResponse(
            answer="No documents have been ingested yet. Upload a document first.",
            sources=[],
        )

    prompt = build_prompt(question, chunks)
    answer = generate_answer(prompt)

    sources = [
        Source(
            source=chunk["metadata"]["source"],
            chunk_index=chunk["metadata"]["chunk_index"],
            page=chunk["metadata"].get("page"),
            similarity=chunk["similarity"],
        )
        for chunk in chunks
    ]

    return ChatResponse(answer=answer, sources=sources)
