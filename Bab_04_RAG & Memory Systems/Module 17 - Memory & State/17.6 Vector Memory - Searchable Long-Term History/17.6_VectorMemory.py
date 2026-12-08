import os
import time
import uuid
from pathlib import Path
from typing import Any, Literal

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


Role = Literal["user", "assistant"]


def embed(texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=texts,
    )
    return [
        item.embedding
        for item in sorted(response.data, key=lambda item: item.index)
    ]


class VectorMemory:
    """Store conversation turns as embeddings for semantic retrieval."""

    def __init__(
        self,
        session_id: str,
        persist_dir: str | Path | None = None,
    ) -> None:
        self.session_id = session_id
        persistence_path = persist_dir or Path(__file__).with_name("vector_memory")
        chroma = chromadb.PersistentClient(path=str(persistence_path))
        collection_name = f"memory_{session_id.replace('-', '_')}"
        self._collection = chroma.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_turn(self, role: Role, content: str) -> None:
        """Embed and store a conversation message."""
        if role not in ("user", "assistant"):
            raise ValueError(f"Unsupported message role: {role!r}")

        embedding = embed([content])[0]
        self._collection.add(
            ids=[str(uuid.uuid4())],
            documents=[content],
            embeddings=[embedding],
            metadatas=[
                {
                    "role": role,
                    "session": self.session_id,
                    "timestamp": time.time(),
                }
            ],
        )

    def recall(
        self,
        query: str,
        k: int = 5,
        role_filter: Role | None = None,
    ) -> list[dict[str, Any]]:
        """Return the most relevant stored turns for a query."""
        if k <= 0:
            return []

        result_count = min(k, self._collection.count())
        if result_count == 0:
            return []

        query_embedding = embed([query])[0]
        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": result_count,
            "include": ["documents", "metadatas", "distances"],
        }
        if role_filter is not None:
            query_kwargs["where"] = {"role": {"$eq": role_filter}}

        results = self._collection.query(**query_kwargs)
        return [
            {
                "content": document,
                "role": metadata["role"],
                "timestamp": metadata["timestamp"],
                "relevance": round(1 - distance / 2, 4),
            }
            for document, metadata, distance in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )
        ]

    def get_relevant_context(self, current_query: str, k: int = 4) -> str:
        """Format recalled turns as context for an LLM."""
        memories = self.recall(current_query, k=k)
        if not memories:
            return ""

        memories.sort(key=lambda memory: memory["timestamp"])
        lines = ["Relevant conversation history:"]
        lines.extend(
            f"{memory['role'].upper()}: {memory['content'][:120]}"
            for memory in memories
        )
        return "\n".join(lines)

    @property
    def size(self) -> int:
        return self._collection.count()


def main() -> None:
    memory = VectorMemory("session_test_001")
    turns = [
        ("user", "I'm building a RAG system. What vector database should I use?"),
        (
            "assistant",
            "For development, start with ChromaDB. For production, "
            "consider Pinecone or Weaviate.",
        ),
        ("user", "What embedding model do you recommend?"),
        (
            "assistant",
            "text-embedding-3-small is a good balance of quality and cost.",
        ),
        ("user", "How should I chunk my documents?"),
        (
            "assistant",
            "Use RecursiveCharacterTextSplitter with chunk_size=512 "
            "and overlap=64 for most cases.",
        ),
        ("user", "What LLM should I use for generation?"),
        (
            "assistant",
            "Claude Sonnet 4.5 or GPT-4o are both excellent for RAG generation.",
        ),
        ("user", "I'm worried about hallucination."),
        (
            "assistant",
            "Add a faithfulness score check after generation using LLM-as-judge.",
        ),
    ]

    for role, content in turns:
        memory.add_turn(role, content)

    print(f"Stored {memory.size} turns")
    query = "Remind me what you said about vector databases?"
    print(memory.get_relevant_context(query, k=3))


if __name__ == "__main__":
    main()
