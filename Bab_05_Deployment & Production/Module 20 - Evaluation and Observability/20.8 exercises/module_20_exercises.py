# 20.8 Module 20 Exercises
import datetime
import json
import os
import random
import sqlite3
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.testclient import TestClient
from openai import OpenAI

load_dotenv()

API_KEY = os.environ.get("OPENROUTER_API_KEY")
BASE_URL = "https://openrouter.ai/api/v1"
LLM_MODEL = "openai/gpt-4o-mini"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


# ----------------------------------------------------------------------
# Exercise 1: Tracer with JSON Span Logging
# ----------------------------------------------------------------------
class SpanTracer:
    def __init__(self):
        self.spans: list[dict] = []

    @contextmanager
    def span(self, name: str, trace_id: str):
        t0 = time.perf_counter()
        attrs: dict = {}
        try:
            yield attrs
        finally:
            rec = {
                "trace_id": trace_id,
                "span": name,
                "duration_ms": round((time.perf_counter() - t0) * 1000, 2),
                "attributes": attrs,
            }
            self.spans.append(rec)
            print(json.dumps(rec))


# ----------------------------------------------------------------------
# Exercise 2: Automated Nightly Evaluation Job
# ----------------------------------------------------------------------
def run_nightly_eval(db_path: str, out_dir: str) -> dict:
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT question, context, answer FROM eval_pairs LIMIT 50").fetchall()

    results = []
    alerts = []
    for q, ctx, ans in rows:
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": 'Score faithfulness (0-1). Return JSON: {"score": float}'},
                {"role": "user", "content": f"Question: {q}\nContext: {ctx}\nAnswer: {ans}"},
            ],
        )
        score = float(json.loads(resp.choices[0].message.content).get("score", 0.0))
        results.append({"question": q, "faithfulness": score})
        if score < 0.75:
            alerts.append(f"Low score ({score:.2f}) for: {q}")

    today = datetime.date.today().isoformat()
    out_file = Path(out_dir) / f"nightly_eval_{today}.json"
    payload = {"date": today, "count": len(results), "results": results, "alerts": alerts}
    out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"file": str(out_file), "alerts": alerts, "results": results}


# ----------------------------------------------------------------------
# Exercise 3 & 4: HallucinationMonitor + Cost Attribution + FastAPI
# ----------------------------------------------------------------------
MODEL_COST_PER_1K = {
    "openai/gpt-4o-mini": (0.00015, 0.0006),
    "openai/gpt-4o": (0.0025, 0.01),
}


class ObservabilityDB:
    def __init__(self, db_path: str):
        self.db_path = db_path
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS eval_pairs (question TEXT, context TEXT, answer TEXT)")
            conn.execute("CREATE TABLE IF NOT EXISTS hallucinations (ts REAL, hallucinated INT, reason TEXT)")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS llm_costs (session_id TEXT, model TEXT, input_tokens INT, output_tokens INT, cost_usd REAL, day TEXT)"
            )

    def record_hallucination(self, hallucinated: bool, reason: str) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT INTO hallucinations VALUES (?, ?, ?)", (time.time(), int(hallucinated), reason))

    def record_cost(self, session_id: str, model: str, in_tok: int, out_tok: int) -> float:
        in_rate, out_rate = MODEL_COST_PER_1K.get(model, (0.001, 0.002))
        cost = round((in_tok / 1000) * in_rate + (out_tok / 1000) * out_rate, 6)
        day = datetime.date.today().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT INTO llm_costs VALUES (?, ?, ?, ?, ?, ?)", (session_id, model, in_tok, out_tok, cost, day))
        return cost


def create_obs_app(db: ObservabilityDB) -> FastAPI:
    app = FastAPI(title="Module 20 Observability API")
    tracer = SpanTracer()

    @app.post("/v1/rag")
    def traced_rag(body: dict) -> dict:
        tid = str(uuid.uuid4())[:8]
        q = body.get("query", "")
        with tracer.span("embedding", tid):
            time.sleep(0.01)
        with tracer.span("retrieval", tid):
            ctx = "FastAPI is an async Python web framework."
        with tracer.span("reranking", tid):
            time.sleep(0.005)
        with tracer.span("generation", tid) as attrs:
            resp = client.chat.completions.create(
                model=LLM_MODEL,
                max_tokens=80,
                messages=[{"role": "user", "content": f"Context: {ctx}\nQuestion: {q}"}],
            )
            ans = resp.choices[0].message.content or ""
            in_tok = resp.usage.prompt_tokens if resp.usage else 10
            out_tok = resp.usage.completion_tokens if resp.usage else 15
            attrs["tokens"] = in_tok + out_tok
        cost = db.record_cost(body.get("session_id", "s1"), LLM_MODEL, in_tok, out_tok)
        if random.random() <= 1.0:  # sample in demo
            db.record_hallucination(False, "grounded")
        return {"trace_id": tid, "answer": ans, "cost_usd": cost}

    @app.get("/monitoring/hallucination-rate")
    def hallucination_rate() -> dict:
        cutoff = time.time() - 7 * 86400
        with sqlite3.connect(db.db_path) as conn:
            rows = conn.execute("SELECT hallucinated FROM hallucinations WHERE ts >= ?", (cutoff,)).fetchall()
        total = len(rows)
        rate = round(sum(r[0] for r in rows) / total, 4) if total else 0.0
        return {"window_days": 7, "samples": total, "hallucination_rate": rate}

    @app.get("/analytics/cost")
    def session_cost(session_id: str) -> dict:
        with sqlite3.connect(db.db_path) as conn:
            row = conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM llm_costs WHERE session_id = ?", (session_id,)).fetchone()
        return {"session_id": session_id, "total_cost_usd": round(row[0], 6)}

    @app.get("/analytics/cost/daily")
    def daily_cost() -> dict:
        with sqlite3.connect(db.db_path) as conn:
            rows = conn.execute("SELECT day, SUM(cost_usd) FROM llm_costs GROUP BY day ORDER BY day DESC LIMIT 30").fetchall()
        return {"daily": [{"date": r[0], "total_cost_usd": round(r[1], 6)} for r in rows]}

    return app


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db_file = str(Path(tmp) / "obs.db")
        db = ObservabilityDB(db_file)
        with sqlite3.connect(db_file) as conn:
            conn.execute("INSERT INTO eval_pairs VALUES (?, ?, ?)", ("What is FastAPI?", "FastAPI is an async Python framework.", "FastAPI is an async Python framework."))

        print("=== Exercise 1, 3, 4: Traced RAG + Monitoring + Cost Endpoints ===")
        app = create_obs_app(db)
        tc = TestClient(app)
        print("POST /v1/rag ->", tc.post("/v1/rag", json={"query": "What is FastAPI?", "session_id": "sess_demo"}).json())
        print("GET /monitoring/hallucination-rate ->", tc.get("/monitoring/hallucination-rate").json())
        print("GET /analytics/cost ->", tc.get("/analytics/cost?session_id=sess_demo").json())
        print("GET /analytics/cost/daily ->", tc.get("/analytics/cost/daily").json())

        print("\n=== Exercise 2: Nightly Eval Job ===")
        print(run_nightly_eval(db_file, tmp))
