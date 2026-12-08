from collections import defaultdict
from dataclasses import dataclass


@dataclass
class RankedResult:
    id: str
    text: str
    score: float


def reciprocal_rank_fusion(
    ranked_lists: list[list[RankedResult]],
    k: int = 60,
    top_n: int = 5,
) -> list[RankedResult]:
    """
    Merge ranked result lists using Reciprocal Rank Fusion.

    The fused score is the sum of 1 / (k + rank) across all lists.
    """
    rrf_scores: dict[str, float] = defaultdict(float)
    result_lookup: dict[str, RankedResult] = {}

    for ranked_list in ranked_lists:
        for rank, result in enumerate(ranked_list, start=1):
            rrf_scores[result.id] += 1.0 / (k + rank)
            result_lookup[result.id] = result

    sorted_ids = sorted(
        rrf_scores,
        key=lambda result_id: rrf_scores[result_id],
        reverse=True,
    )
    return [
        RankedResult(
            id=result_id,
            text=result_lookup[result_id].text,
            score=round(rrf_scores[result_id], 6),
        )
        for result_id in sorted_ids[:top_n]
    ]


bm25_results = [
    RankedResult("d3", "BM25 is a keyword retrieval algorithm", 0.91),
    RankedResult("d1", "RAG combines retrieval and generation", 0.78),
    RankedResult("d5", "Hybrid search blends BM25 and vector search", 0.65),
    RankedResult("d2", "Vector databases store embeddings", 0.40),
]
vector_results = [
    RankedResult("d1", "RAG combines retrieval and generation", 0.95),
    RankedResult("d5", "Hybrid search blends BM25 and vector search", 0.88),
    RankedResult("d4", "Chunking splits documents into smaller pieces", 0.72),
    RankedResult("d2", "Vector databases store embeddings", 0.61),
]
merged = reciprocal_rank_fusion(
    [bm25_results, vector_results],
    k=60,
    top_n=4,
)

print("RRF merged results:")
for result in merged:
    print(f" [{result.score:.6f}] {result.text}")
