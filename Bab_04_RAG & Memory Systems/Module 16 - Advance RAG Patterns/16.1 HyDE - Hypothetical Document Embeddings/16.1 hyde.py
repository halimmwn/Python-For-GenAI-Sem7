import os
from dataclasses import dataclass
from typing import Any, Protocol

from anthropic import Anthropic
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
openai_client = OpenAI(
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)
anthropic_client = Anthropic(
    api_key=os.environ.get("XKIRO_API_KEY"),
    base_url="https://api.xkiro.com",
)


@dataclass
class RetrievedChunk:
    text: str
    doc_id: str
    chunk_index: int
    score: float
    metadata: dict[str, Any]


class Collection(Protocol):
    def count(self) -> int: ...

    def query(self, **kwargs: Any) -> dict[str, Any]: ...


class Retriever(Protocol):
    _collection: Collection


def generate_hypothetical_document(query: str) -> str:
    """Generate a short passage that could directly answer the query."""
    response = anthropic_client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=300,
        system=(
            "Write a short, factual passage of 3-5 sentences that directly "
            "answers the given question. Write as if you are the ideal document "
            "to retrieve. Be specific and informative. Do not refer to this "
            "passage; provide only its content."
        ),
        messages=[{"role": "user", "content": f"Question: {query}"}],
    )
    return response.content[0].text


def _embed_text(text: str) -> list[float]:
    response = openai_client.embeddings.create(
        model="text-embedding-3-small",
        input=[text],
    )
    return response.data[0].embedding


def hyde_retrieve(
    query: str,
    retriever: Retriever,
    k: int = 5,
    use_both: bool = True,
) -> list[RetrievedChunk]:
    """Retrieve chunks using a generated hypothetical document."""
    if k <= 0 or retriever._collection.count() == 0:
        return []

    hypothesis = generate_hypothetical_document(query)
    print(f"Hypothesis: {hypothesis[:100]}...")

    query_embeddings = [_embed_text(hypothesis)]
    if use_both:
        query_embeddings.append(_embed_text(query))

    chunks_by_id: dict[tuple[str, int], RetrievedChunk] = {}
    for query_embedding in query_embeddings:
        results = retriever._collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            include=["documents", "distances", "metadatas"],
        )

        for text, distance, metadata in zip(
            results["documents"][0],
            results["distances"][0],
            results["metadatas"][0],
        ):
            chunk_metadata = metadata or {}
            doc_id = chunk_metadata.get("doc_id", "")
            chunk_index = chunk_metadata.get("chunk_index", 0)
            chunk_id = (doc_id, chunk_index)
            chunk = RetrievedChunk(
                text=text,
                doc_id=doc_id,
                chunk_index=chunk_index,
                score=round(1 - distance / 2, 4),
                metadata=chunk_metadata,
            )
            existing_chunk = chunks_by_id.get(chunk_id)
            if existing_chunk is None or chunk.score > existing_chunk.score:
                chunks_by_id[chunk_id] = chunk

    return sorted(
        chunks_by_id.values(),
        key=lambda chunk: chunk.score,
        reverse=True,
    )[:k]
