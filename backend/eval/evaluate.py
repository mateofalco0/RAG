"""
Retrieval evaluation script: for each question in eval_set.json, checks
whether the expected chunk shows up in the top-k search results, and
reports an overall hit rate.

Usage (run from the backend/ directory, with the venv activated):
    python -m eval.evaluate
"""

import json
from pathlib import Path

from app.config import TOP_K
from app.embeddings import embed_query
from app.vectorstore import search_similar_chunks

EVAL_SET_PATH = Path(__file__).parent / "eval_set.json"


def is_expected_chunk(chunk: dict, expected_source: str, expected_snippet: str) -> bool:
    source_matches = chunk["metadata"].get("source") == expected_source
    snippet_matches = expected_snippet.lower() in chunk["content"].lower()
    return source_matches and snippet_matches


def evaluate_question(item: dict) -> tuple[bool, int | None]:
    """Return (hit, rank) where rank is the 1-based position of the
    expected chunk in the results, or None if it wasn't found."""
    query_embedding = embed_query(item["question"])
    results = search_similar_chunks(query_embedding, top_k=TOP_K)

    for rank, chunk in enumerate(results, start=1):
        if is_expected_chunk(chunk, item["expected_source"], item["expected_snippet"]):
            return True, rank

    return False, None


def main() -> None:
    eval_set = json.loads(EVAL_SET_PATH.read_text())

    hits = 0
    for item in eval_set:
        hit, rank = evaluate_question(item)
        status = f"HIT  (rank {rank})" if hit else "MISS"
        print(f"[{status}] {item['question']}")
        if hit:
            hits += 1

    total = len(eval_set)
    print(f"\n{hits}/{total} correct chunks found in top-{TOP_K} ({hits / total:.0%})")


if __name__ == "__main__":
    main()
