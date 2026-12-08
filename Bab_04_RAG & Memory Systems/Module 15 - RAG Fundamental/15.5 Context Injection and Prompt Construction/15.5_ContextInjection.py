from dataclasses import dataclass


@dataclass
class RetrievedChunk:
    text: str
    doc_id: str
    chunk_index: int
    score: float
    metadata: dict


@dataclass
class RAGPromptBuilder:
    """Assemble a prompt from a query and retrieved chunks."""

    system_template: str = (
        "You are a helpful assistant. Answer the user's question "
        "using ONLY the provided context. If the context does not contain "
        'enough information to answer, say "I don\'t have enough information '
        'to answer that." Do not make up facts. Do not use knowledge outside '
        "the provided context."
    )
    max_context_chars: int = 8000

    def build(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        min_score: float = 0.3,
    ) -> tuple[str, str]:
        """Return the system prompt and user message."""
        relevant_chunks = [chunk for chunk in chunks if chunk.score >= min_score]
        context_parts = []

        for i, chunk in enumerate(relevant_chunks):
            source_label = (
                f"[Source {i + 1}: {chunk.doc_id}, chunk {chunk.chunk_index}]"
            )
            block = f"{source_label}\n{chunk.text}"
            candidate_context = "\n\n---\n\n".join(context_parts + [block])
            if len(candidate_context) > self.max_context_chars:
                break
            context_parts.append(block)

        context = "\n\n---\n\n".join(context_parts)
        if not context:
            context = "No relevant context found."

        user_message = f"""Context:
{context}
---

Question: {query}"""
        return self.system_template, user_message


builder = RAGPromptBuilder()
chunks = [
    RetrievedChunk("RAG retrieves documents at inference time.", "guide", 0, 0.92, {}),
    RetrievedChunk(
        "Chunking splits documents into embeddable pieces.",
        "guide",
        1,
        0.78,
        {},
    ),
]
system, user = builder.build("How does RAG handle long documents?", chunks)
print("System:", system[:80], "...")
print("\nUser:", user[:200], "...")
