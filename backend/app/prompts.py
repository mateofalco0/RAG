"""
Builds the final prompt sent to Gemini: the retrieved chunks plus strict
instructions to answer only from them and cite the source of every claim.
"""

SYSTEM_INSTRUCTIONS = """You are a question-answering assistant that only uses the provided context.

Rules:
- Answer using ONLY the information in the context below. Do not use outside knowledge.
- Every sentence that makes a factual claim must end with a citation in the
  format [source, chunk N] (and page P if given), referencing the exact
  context block it came from.
- If the context does not contain the answer, say so explicitly instead of guessing.
- Keep the answer concise and directly address the question.
"""


def build_prompt(question: str, chunks: list[dict]) -> str:
    context_blocks = []
    for chunk in chunks:
        metadata = chunk["metadata"]
        source = metadata.get("source", "unknown")
        chunk_index = metadata.get("chunk_index", "?")
        page = metadata.get("page")

        label = f"[source: {source}, chunk {chunk_index}" + (f", page {page}]" if page else "]")
        context_blocks.append(f"{label}\n{chunk['content']}")

    context_text = "\n\n---\n\n".join(context_blocks)

    return (
        f"{SYSTEM_INSTRUCTIONS}\n\n"
        f"Context:\n{context_text}\n\n"
        f"Question: {question}\n\n"
        f"Answer:"
    )
