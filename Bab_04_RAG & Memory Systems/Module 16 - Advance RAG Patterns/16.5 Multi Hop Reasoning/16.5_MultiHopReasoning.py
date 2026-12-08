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


def extract_follow_up_queries(
    original_question: str,
    retrieved_context: str,
    answer_so_far: str,
) -> dict[str, Any]:
    """Determine whether more retrieval queries are needed."""
    response = client.chat.completions.create(
        model="openai/gpt-4o",
        max_tokens=256,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": """Determine whether the retrieved context fully answers the question.
If more information is needed, suggest follow-up search queries.
Return a JSON object with this structure:
{"needs_more": true, "follow_up_queries": ["query1", "query2"]}""",
            },
            {
                "role": "user",
                "content": f"""Original question: {original_question}
Retrieved context:
{retrieved_context}
Partial answer: {answer_so_far}

Does the context fully answer the question? If not, what else should be retrieved?""",
            },
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The follow-up query model returned an empty response.")

    result = json.loads(content)
    if not isinstance(result, dict):
        raise ValueError("The follow-up response must be a JSON object.")

    needs_more = result.get("needs_more")
    follow_up_queries = result.get("follow_up_queries")
    if not isinstance(needs_more, bool):
        raise ValueError('"needs_more" must be a boolean.')
    if not isinstance(follow_up_queries, list) or not all(
        isinstance(query, str) for query in follow_up_queries
    ):
        raise ValueError('"follow_up_queries" must be a list of strings.')

    return {
        "needs_more": needs_more,
        "follow_up_queries": follow_up_queries,
    }


def multi_hop_rag(
    question: str,
    retriever: Retriever,
    max_hops: int = 3,
    k_per_hop: int = 3,
) -> dict[str, Any]:
    """Retrieve context iteratively, generating follow-up queries as needed."""
    if max_hops < 1:
        raise ValueError("max_hops must be at least 1.")
    if k_per_hop < 1:
        raise ValueError("k_per_hop must be at least 1.")

    all_chunks: list[RetrievedChunk] = []
    seen_ids: set[str] = set()
    queries_used = [question]

    for hop in range(max_hops):
        current_query = queries_used[-1]
        new_chunks = retriever.retrieve(current_query, k=k_per_hop)
        for chunk in new_chunks:
            chunk_id = f"{chunk.doc_id}_{chunk.chunk_index}"
            if chunk_id not in seen_ids:
                seen_ids.add(chunk_id)
                all_chunks.append(chunk)

        if hop == max_hops - 1:
            break

        context_so_far = "\n\n".join(chunk.text for chunk in all_chunks)
        check = extract_follow_up_queries(
            original_question=question,
            retrieved_context=context_so_far[:2000],
            answer_so_far="[not yet generated]",
        )
        follow_up_queries = check["follow_up_queries"]
        if not check["needs_more"] or not follow_up_queries:
            break

        next_query = follow_up_queries[0]
        queries_used.append(next_query)
        print(f" Hop {hop + 2}: searching for '{next_query}'")

    return {
        "chunks": all_chunks,
        "hops": len(queries_used),
        "queries_used": queries_used,
    }
