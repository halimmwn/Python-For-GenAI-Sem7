import os
from dataclasses import dataclass
from typing import Any, Callable, Protocol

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
class Chunk:
    text: str
    doc_id: str
    chunk_index: int
    char_start: int
    char_end: int


@dataclass
class RetrievedChunk:
    text: str
    doc_id: str
    chunk_index: int
    score: float
    metadata: dict[str, Any]


class Indexer(Protocol):
    def index_chunks(self, chunks: list[Chunk]) -> None: ...


class Retriever(Protocol):
    def retrieve(
        self,
        query: str,
        k: int,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]: ...


class PromptBuilder(Protocol):
    def build(
        self,
        query: str,
        chunks: list[RetrievedChunk],
    ) -> tuple[str, str]: ...


class Reranker(Protocol):
    def __call__(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        top_k: int,
    ) -> list[RetrievedChunk]: ...


Chunker = Callable[..., list[Chunk]]


class RAGPipeline:
    """Run the full RAG process: indexing, retrieval, reranking, and generation."""

    def __init__(
        self,
        indexer: Indexer,
        retriever: Retriever,
        prompt_builder: PromptBuilder,
        chunkers: dict[str, Chunker],
        reranker: Reranker | None = None,
        use_reranking: bool = False,
        first_pass_k: int = 10,
        final_k: int = 3,
    ) -> None:
        self.indexer = indexer
        self.retriever = retriever
        self.prompt_builder = prompt_builder
        self.chunkers = chunkers
        self.reranker = reranker
        self.use_reranking = use_reranking
        self.first_pass_k = first_pass_k
        self.final_k = final_k

    def add_documents(
        self,
        texts: list[str],
        doc_ids: list[str],
        strategy: str = "recursive",
        **chunk_kwargs: Any,
    ) -> None:
        """Chunk, embed, and index documents."""
        if len(texts) != len(doc_ids):
            raise ValueError("texts and doc_ids must have the same length.")
        if strategy not in self.chunkers:
            raise ValueError(f"Unknown chunking strategy: {strategy}")

        chunker = self.chunkers[strategy]
        all_chunks = []
        for text, doc_id in zip(texts, doc_ids):
            all_chunks.extend(chunker(text, doc_id, **chunk_kwargs))

        self.indexer.index_chunks(all_chunks)

    def query(
        self,
        question: str,
        metadata_filter: dict[str, Any] | None = None,
        model: str = "claude-sonnet-4-5",
    ) -> dict[str, Any]:
        """Retrieve context, generate an answer, and return source information."""
        if self.use_reranking:
            if self.reranker is None:
                raise ValueError("A reranker is required when reranking is enabled.")
            chunks = self.retriever.retrieve(
                question,
                k=self.first_pass_k,
                metadata_filter=metadata_filter,
            )
            chunks = self.reranker(question, chunks, top_k=self.final_k)
        else:
            chunks = self.retriever.retrieve(
                question,
                k=self.final_k,
                metadata_filter=metadata_filter,
            )

        system, user = self.prompt_builder.build(question, chunks)

        if "claude" in model:
            response = anthropic_client.messages.create(
                model=model,
                max_tokens=1024,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            answer = response.content[0].text
        else:
            response = openai_client.chat.completions.create(
                model=model,
                max_tokens=1024,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            answer = response.choices[0].message.content

        return {
            "question": question,
            "answer": answer,
            "context": "\n\n".join(chunk.text for chunk in chunks),
            "sources": [
                {"doc_id": chunk.doc_id, "score": chunk.score}
                for chunk in chunks
            ],
            "chunks_used": len(chunks),
        }
