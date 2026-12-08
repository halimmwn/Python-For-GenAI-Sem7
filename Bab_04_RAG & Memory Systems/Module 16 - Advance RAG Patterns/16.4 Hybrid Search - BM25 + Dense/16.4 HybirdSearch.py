import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi


@dataclass
class HybridDocument:
    id: str
    text: str
    embedding: list[float] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class HybridSearchEngine:
    """Combine BM25 sparse retrieval with dense embedding retrieval."""

    def __init__(self, alpha: float = 0.5) -> None:
        if not 0 <= alpha <= 1:
            raise ValueError("alpha must be between 0 and 1.")

        self.alpha = alpha
        self._docs: list[HybridDocument] = []
        self._bm25: BM25Okapi | None = None
        self._matrix: np.ndarray | None = None

    def add_documents(self, docs: list[HybridDocument]) -> None:
        if not docs:
            raise ValueError("At least one document is required.")

        self._docs = docs
        self._bm25 = BM25Okapi([tokenize(document.text) for document in docs])

        embeddings = np.array(
            [document.embedding for document in docs],
            dtype=np.float32,
        )
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        self._matrix = embeddings / np.where(norms == 0, 1, norms)

    def search(
        self,
        query: str,
        query_embedding: Sequence[float],
        k: int = 5,
    ) -> list[tuple[HybridDocument, float]]:
        if not self._docs or self._bm25 is None or self._matrix is None:
            raise RuntimeError("No documents indexed.")

        bm25_raw = np.array(
            self._bm25.get_scores(tokenize(query)),
            dtype=np.float32,
        )
        bm25_max = bm25_raw.max()
        bm25_scores = bm25_raw / bm25_max if bm25_max > 0 else bm25_raw

        query_vector = np.array(query_embedding, dtype=np.float32)
        query_norm = np.linalg.norm(query_vector)
        if query_norm > 0:
            query_vector = query_vector / query_norm

        dense_scores = self._matrix @ query_vector
        dense_scores = (dense_scores + 1.0) / 2.0
        final_scores = (
            self.alpha * dense_scores
            + (1 - self.alpha) * bm25_scores
        )

        top_indices = np.argsort(final_scores)[::-1][:k]
        return [
            (self._docs[int(index)], float(final_scores[index]))
            for index in top_indices
        ]


rng = np.random.default_rng(42)
dimension = 8
corpus_texts = [
    "RAG combines retrieval and generation for question answering",
    "BM25 is a sparse retrieval algorithm based on term frequency inverse document frequency",
    "Vector databases store dense embeddings for semantic similarity search",
    "Hybrid search blends BM25 keyword matching with dense embedding retrieval",
    "Chunking splits documents into pieces small enough to embed accurately",
]
documents = [
    HybridDocument(
        id=f"d{i}",
        text=text,
        embedding=rng.standard_normal(dimension).tolist(),
    )
    for i, text in enumerate(corpus_texts)
]

engine = HybridSearchEngine(alpha=0.4)
engine.add_documents(documents)
query = "how to blend keyword and semantic search"
query_embedding = rng.standard_normal(dimension).tolist()
results = engine.search(query, query_embedding, k=3)

print("Hybrid search results:")
for document, score in results:
    print(f" [{score:.4f}] {document.text}")
