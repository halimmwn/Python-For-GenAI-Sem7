import json
import math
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
class RAGEvalResult:
    question: str
    answer: str
    context: str
    ground_truth: str
    faithfulness: float
    answer_relevance: float
    context_recall: float


class RAGPipeline(Protocol):
    def query(self, question: str) -> dict[str, Any]: ...


def _evaluate_score(instruction: str, details: str) -> float:
    response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        max_tokens=128,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    f"{instruction} Return a JSON object with a numeric "
                    '"score" between 0 and 1.'
                ),
            },
            {"role": "user", "content": details},
        ],
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The evaluation model returned an empty response.")

    data = json.loads(content)
    if not isinstance(data, dict):
        raise ValueError("The evaluation response must be a JSON object.")

    score = data.get("score")
    if (
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not math.isfinite(score)
        or not 0 <= score <= 1
    ):
        raise ValueError("The evaluation score must be a number between 0 and 1.")

    return float(score)


def evaluate_faithfulness(answer: str, context: str) -> float:
    """Score how faithfully the answer is grounded in the context."""
    return _evaluate_score(
        "Score how much of the answer's claims are supported by the context.",
        f"Context:\n{context}\n\nAnswer:\n{answer}",
    )


def evaluate_answer_relevance(question: str, answer: str) -> float:
    """Score how well the answer addresses the question."""
    return _evaluate_score(
        "Score how well the answer addresses the question.",
        f"Question: {question}\n\nAnswer: {answer}",
    )


def evaluate_context_recall(context: str, ground_truth: str) -> float:
    """Score how much ground-truth information is present in the context."""
    return _evaluate_score(
        "Score how much of the ground-truth information is present in the context.",
        f"Ground truth:\n{ground_truth}\n\nContext:\n{context}",
    )


def run_rag_eval(
    test_cases: list[dict[str, str]],
    pipeline: RAGPipeline,
) -> list[RAGEvalResult]:
    """Evaluate a RAG pipeline against question and ground-truth test cases."""
    results = []
    for case in test_cases:
        question = case["question"]
        ground_truth = case["ground_truth"]
        output = pipeline.query(question)
        answer = output["answer"]
        context = output["context"]

        results.append(
            RAGEvalResult(
                question=question,
                answer=answer,
                context=context,
                ground_truth=ground_truth,
                faithfulness=evaluate_faithfulness(answer, context),
                answer_relevance=evaluate_answer_relevance(question, answer),
                context_recall=evaluate_context_recall(context, ground_truth),
            )
        )

    return results


def print_eval_report(results: list[RAGEvalResult]) -> None:
    if not results:
        print("No evaluation results.")
        return

    metrics = ["faithfulness", "answer_relevance", "context_recall"]
    print(f"{'Metric':<22}{'Mean':>8}{'Min':>8}{'Max':>8}")
    print("-" * 46)

    for metric in metrics:
        scores = [getattr(result, metric) for result in results]
        mean_score = sum(scores) / len(scores)
        print(
            f"{metric:<22}{mean_score:>8.3f}"
            f"{min(scores):>8.3f}{max(scores):>8.3f}"
        )

    print(f"\nTotal evaluated: {len(results)} questions")
