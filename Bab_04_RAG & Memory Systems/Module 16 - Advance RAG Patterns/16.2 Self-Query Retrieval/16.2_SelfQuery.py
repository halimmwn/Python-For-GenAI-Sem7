import json
import os
from typing import Any, Literal

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field

load_dotenv()
client = OpenAI(
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


class MetadataFilter(BaseModel):
    field: str = Field(description="Metadata field name to filter on.")
    operator: Literal["eq", "ne", "gt", "gte", "lt", "lte", "in"] = Field(
        description="Comparison operator."
    )
    value: Any = Field(description="Value to compare against.")


class ParsedQuery(BaseModel):
    semantic_query: str = Field(
        description="Core semantic search query without filter conditions."
    )
    filters: list[MetadataFilter] = Field(
        description="Metadata filters to apply before semantic search."
    )
    explanation: str = Field(description="Brief explanation of extracted details.")


def self_query_parse(
    natural_language_query: str,
    available_metadata_fields: dict[str, str],
) -> ParsedQuery:
    """Parse a natural-language query into a semantic query and metadata filters."""
    fields_description = "\n".join(
        f"- {name}: {description}"
        for name, description in available_metadata_fields.items()
    )
    response = client.chat.completions.create(
        model="openai/gpt-4o",
        max_tokens=512,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": f"""Parse natural-language queries into structured search queries.
Extract the core semantic intent and any metadata filters.

Available metadata fields:
{fields_description}

Return a JSON object with this structure:
{{
  "semantic_query": "core topic to search for",
  "filters": [
    {{"field": "field_name", "operator": "eq|ne|gt|gte|lt|lte|in", "value": "value"}}
  ],
  "explanation": "what was extracted"
}}""",
            },
            {"role": "user", "content": natural_language_query},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The self-query model returned an empty response.")

    parsed_query = ParsedQuery.model_validate(json.loads(content))
    unknown_fields = {
        metadata_filter.field
        for metadata_filter in parsed_query.filters
        if metadata_filter.field not in available_metadata_fields
    }
    if unknown_fields:
        raise ValueError(
            f"The model returned unknown metadata fields: {sorted(unknown_fields)}"
        )

    return parsed_query


def apply_filters_to_chroma(
    filters: list[MetadataFilter],
) -> dict[str, Any] | None:
    """Convert parsed metadata filters into a ChromaDB where clause."""
    if not filters:
        return None

    operator_map = {
        "eq": "$eq",
        "ne": "$ne",
        "gt": "$gt",
        "gte": "$gte",
        "lt": "$lt",
        "lte": "$lte",
        "in": "$in",
    }
    conditions = [
        {metadata_filter.field: {
            operator_map[metadata_filter.operator]: metadata_filter.value
        }}
        for metadata_filter in filters
    ]
    if len(conditions) == 1:
        return conditions[0]
    return {"$and": conditions}


METADATA_FIELDS = {
    "category": "Document category: tutorial, reference, case_study, benchmark",
    "year": "Publication year as an integer, for example 2024",
    "language": "Programming language, such as Python, JavaScript, or Rust",
    "difficulty": "Content difficulty: beginner, intermediate, advanced",
}

queries = [
    "Find Python tutorials about RAG from 2024",
    "Advanced benchmarks comparing LLM retrieval methods",
    "Beginner-friendly introduction to vector databases",
]

for query in queries:
    parsed = self_query_parse(query, METADATA_FIELDS)
    chroma_filter = apply_filters_to_chroma(parsed.filters)
    print(f"Query: {query}")
    print(f"Semantic: {parsed.semantic_query}")
    print(f"Chroma filter: {chroma_filter}")
    print(f"Explanation: {parsed.explanation}")
    print()
