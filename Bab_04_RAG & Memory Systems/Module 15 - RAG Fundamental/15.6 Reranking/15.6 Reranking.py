import json
import os
from dataclasses import dataclass
from typing import Any, Protocol

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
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


class Retriever(Protocol):
    def retrieve(self, query: str, k: int) -> list[RetrievedChunk]: ...


def llm_rerank(
    query: str,
    chunks: list[RetrievedChunk],
    top_k: int = 3,
) -> list[RetrievedChunk]:
    """Score candidate relevance with an LLM and return the highest-ranked chunks."""
    if not chunks or top_k <= 0:
        return []

    candidate_texts = "\n\n".join(
        f"[Candidate {i + 1}]\n{chunk.text}" for i, chunk in enumerate(chunks)
    )
    prompt = f"""Score each candidate's relevance to the query on a scale of 0-10.
Return a JSON object with a "scores" array of numbers, one per candidate, in order.

Query: {query}

Candidates:
{candidate_texts}"""

    response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        max_tokens=256,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "Return only valid JSON."},
            {"role": "user", "content": prompt},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The reranking model returned an empty response.")

    try:
        result = json.loads(content)
    except json.JSONDecodeError as error:
        raise ValueError("The reranking model returned invalid JSON.") from error

    if not isinstance(result, dict) or not isinstance(result.get("scores"), list):
        raise ValueError('The reranking response must contain a "scores" array.')
    if len(result["scores"]) != len(chunks):
        raise ValueError("The number of reranking scores must match the candidate count.")

    scores = [float(score) for score in result["scores"]]
    if any(score < 0 or score > 10 for score in scores):
        raise ValueError("Reranking scores must be between 0 and 10.")

    scored_chunks = sorted(
        zip(chunks, scores),
        key=lambda item: item[1],
        reverse=True,
    )
    reranked = []
    for chunk, score in scored_chunks[:top_k]:
        chunk.score = score / 10
        reranked.append(chunk)

    return reranked


def retrieve_and_rerank(
    query: str,
    retriever: Retriever,
    first_pass_k: int = 10,
    final_k: int = 3,
) -> list[RetrievedChunk]:
    """Retrieve an initial candidate set, then rerank it."""
    candidates = retriever.retrieve(query, k=first_pass_k)
    if len(candidates) <= final_k:
        return candidates
    return llm_rerank(query, candidates, top_k=final_k)
