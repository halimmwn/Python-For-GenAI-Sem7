import os
from dataclasses import dataclass
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
openai_client = OpenAI(
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


@dataclass
class RetrievedChunk:
    text: str
    doc_id: str
    chunk_index: int
    score: float
    metadata: dict[str, Any]


class RAGRetriever:
    """Retrieve relevant chunks from a ChromaDB collection."""

    def __init__(self, collection: Any) -> None:
        self._collection = collection

    def retrieve(
        self,
        query: str,
        k: int = 5,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        """Embed the query and return the top-k most relevant chunks."""
        collection_count = self._collection.count()
        if k <= 0 or collection_count == 0:
            return []

        response = openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=[query],
        )
        query_embedding = response.data[0].embedding
        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": min(k, collection_count),
            "include": ["documents", "distances", "metadatas"],
        }
        if metadata_filter:
            query_kwargs["where"] = metadata_filter

        results = self._collection.query(**query_kwargs)
        chunks = []
        for text, distance, metadata in zip(
            results["documents"][0],
            results["distances"][0],
            results["metadatas"][0],
        ):
            chunk_metadata = metadata or {}
            similarity = 1 - (distance / 2)
            chunks.append(
                RetrievedChunk(
                    text=text,
                    doc_id=chunk_metadata.get("doc_id", ""),
                    chunk_index=chunk_metadata.get("chunk_index", 0),
                    score=round(similarity, 4),
                    metadata=chunk_metadata,
                )
            )

        return sorted(chunks, key=lambda chunk: chunk.score, reverse=True)
