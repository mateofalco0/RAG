"""
A small, dependency-free re-implementation of the "recursive character
text splitter" idea: try to cut text on natural boundaries (paragraphs,
then lines, then sentences, then words) before falling back to a hard
character cut. This keeps chunks close to chunk_size while avoiding
splitting in the middle of a word whenever possible.
"""

# Ordered from "nicest place to cut" to "last resort".
DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text into overlapping chunks of at most ~chunk_size characters."""
    chunks = _recursive_split(text, DEFAULT_SEPARATORS, chunk_size, chunk_overlap)
    # Drop empty/whitespace-only chunks that can appear after splitting.
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def _recursive_split(
    text: str, separators: list[str], chunk_size: int, chunk_overlap: int
) -> list[str]:
    separator = separators[0]
    remaining_separators = separators[1:]

    pieces = list(text) if separator == "" else text.split(separator)

    final_chunks: list[str] = []
    pieces_to_merge: list[str] = []

    for piece in pieces:
        if len(piece) < chunk_size:
            pieces_to_merge.append(piece)
            continue

        # This single piece is still too big: flush what we have, then
        # recurse into it with the next, finer-grained separator.
        if pieces_to_merge:
            final_chunks.extend(_merge_pieces(pieces_to_merge, separator, chunk_size, chunk_overlap))
            pieces_to_merge = []

        if remaining_separators:
            final_chunks.extend(_recursive_split(piece, remaining_separators, chunk_size, chunk_overlap))
        else:
            final_chunks.append(piece)

    if pieces_to_merge:
        final_chunks.extend(_merge_pieces(pieces_to_merge, separator, chunk_size, chunk_overlap))

    return final_chunks


def _merge_pieces(pieces: list[str], separator: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Greedily glue small pieces back together up to chunk_size, keeping
    the last few pieces of each chunk as the start of the next one
    (the "overlap") so context isn't lost at chunk boundaries.
    """
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    def current_text() -> str:
        return separator.join(current)

    for piece in pieces:
        added_len = len(piece) + (len(separator) if current else 0)

        if current and current_len + added_len > chunk_size:
            chunks.append(current_text())

            # Build the overlap: keep trailing pieces whose combined
            # length is <= chunk_overlap, drop the rest from the front.
            while current and current_len > chunk_overlap:
                removed = current.pop(0)
                current_len -= len(removed) + len(separator)
            current_len = max(current_len, 0)

        current.append(piece)
        current_len += len(piece) + (len(separator) if len(current) > 1 else 0)

    if current:
        chunks.append(current_text())

    return chunks
