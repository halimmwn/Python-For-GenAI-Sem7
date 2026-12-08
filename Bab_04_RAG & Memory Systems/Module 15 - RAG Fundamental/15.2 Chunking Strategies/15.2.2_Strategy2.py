from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    doc_id: str
    chunk_index: int
    char_start: int
    char_end: int


def recursive_split(
    text: str,
    doc_id: str,
    chunk_size: int = 512,
    overlap: int = 64,
    separators: list[str] | None = None,
) -> list[Chunk]:
    """
    Split text on natural boundaries (paragraphs, sentences, then words).

    This preserves semantic units better than fixed-size splitting and follows
    the same approach as LangChain's RecursiveCharacterTextSplitter.
    """
    if separators is None:
        separators = ["\n\n", "\n", ". ", "! ", "? ", " ", ""]

    def _split(text: str, seps: list[str]) -> list[str]:
        if not seps or len(text) <= chunk_size:
            return [text]

        sep = seps[0]
        parts = text.split(sep) if sep else list(text)
        result: list[str] = []
        current = ""

        for part in parts:
            candidate = f"{current}{sep}{part}" if current else part
            if len(candidate) > chunk_size and current:
                result.append(current)
                current = part
            else:
                current = candidate

        if current:
            result.append(current)

        final: list[str] = []
        for chunk in result:
            if len(chunk) > chunk_size:
                final.extend(_split(chunk, seps[1:]))
            else:
                final.append(chunk)
        return final

    raw_chunks = _split(text, separators)
    chunks_with_overlap: list[str] = []
    for i, chunk in enumerate(raw_chunks):
        if i > 0 and overlap > 0:
            previous_chunk = raw_chunks[i - 1]
            suffix = previous_chunk[-overlap:]
            chunk = suffix + chunk
        chunks_with_overlap.append(chunk)

    return [
        Chunk(
            text=chunk,
            doc_id=doc_id,
            chunk_index=i,
            char_start=0,
            char_end=len(chunk),
        )
        for i, chunk in enumerate(chunks_with_overlap)
    ]


text = """
RAG stands for Retrieval-Augmented Generation.
It combines a retriever and a generator. The retriever finds relevant
documents from a knowledge base. The generator uses those documents
to produce a grounded answer.
There are three main variants of RAG: naive RAG, advanced RAG, and
modular RAG. Each offers different trade-offs in complexity and quality.
"""

chunks = recursive_split(
    text.strip(),
    "rag_doc",
    chunk_size=150,
    overlap=20,
)
for c in chunks:
    print(f" Chunk {c.chunk_index} ({len(c.text)} chars): {c.text[:60]}...")