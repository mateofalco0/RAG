"""
Entry point 2: interactive CLI chat. Type a question, get an answer
grounded in your ingested documents, with citations for every claim.

Usage:
    python query.py
"""

from app.embeddings import embed_query, generate_answer
from app.prompts import build_prompt
from app.vectorstore import search_similar_chunks


def answer_question(question: str) -> str:
    query_embedding = embed_query(question)
    chunks = search_similar_chunks(query_embedding)

    if not chunks:
        return "No documents have been ingested yet. Run ingest.py first."

    prompt = build_prompt(question, chunks)
    return generate_answer(prompt)


def main() -> None:
    print("RAG CLI — ask a question about your ingested documents.")
    print("Type 'exit' or Ctrl+C to quit.\n")

    while True:
        try:
            question = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not question:
            continue
        if question.lower() in ("exit", "quit"):
            break

        answer = answer_question(question)
        print(f"\n{answer}\n")


if __name__ == "__main__":
    main()
