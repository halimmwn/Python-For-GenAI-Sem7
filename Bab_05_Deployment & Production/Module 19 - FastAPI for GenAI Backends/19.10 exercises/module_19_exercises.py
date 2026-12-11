# 19.10 Module 19 Exercises
import asyncio
import json
import os
import sqlite3
import tempfile
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

load_dotenv()

API_KEY = os.environ.get("OPENROUTER_API_KEY")
BASE_URL = "https://openrouter.ai/api/v1"
LLM_MODEL = "openai/gpt-4o-mini"
EMBED_MODEL = "openai/text-embedding-3-small"


# ----------------------------------------------------------------------
# Exercise 2: SQLite ConversationStore
# ----------------------------------------------------------------------
class ConversationStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, role TEXT, content TEXT, ts REAL)"
            )

    def append(self, session_id: str, role: str, content: str) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO history (session_id, role, content, ts) VALUES (?, ?, ?, ?)",
                (session_id, role, content, time.time()),
            )

    def get_session(self, session_id: str) -> list[dict]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT role, content, ts FROM history WHERE session_id = ? ORDER BY id",
                (session_id,),
            ).fetchall()
        return [{"role": r[0], "content": r[1], "ts": r[2]} for r in rows]


class EmbedRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=100)


class StreamChatRequest(BaseModel):
    session_id: str = "default"
    prompt: str = Field(..., min_length=1)


def create_exercise_app(db_path: str) -> FastAPI:
    app = FastAPI(title="Module 19 Exercises API")
    store = ConversationStore(db_path)
    metrics_state = {"http_requests_total": 0, "llm_tokens_total": 0}

    @app.middleware("http")
    async def count_requests(request, call_next):
        metrics_state["http_requests_total"] += 1
        return await call_next(request)

    # Exercise 1: /v1/embed
    @app.post("/v1/embed")
    async def embed_endpoint(req: EmbedRequest) -> dict:
        client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)
        try:
            resp = await client.embeddings.create(model=EMBED_MODEL, input=req.texts)
            vectors = [e.embedding for e in sorted(resp.data, key=lambda x: x.index)]
            return {"count": len(vectors), "dimension": len(vectors[0]), "embeddings": vectors}
        finally:
            await client.close()

    # Exercise 2: Streaming chat + Session history
    @app.post("/v1/chat/stream")
    async def chat_stream(req: StreamChatRequest) -> StreamingResponse:
        store.append(req.session_id, "user", req.prompt)

        async def _gen():
            client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)
            full_reply = []
            total_tokens = 0
            try:
                stream = await client.chat.completions.create(
                    model=LLM_MODEL,
                    max_tokens=120,
                    messages=[{"role": "user", "content": req.prompt}],
                    stream=True,
                    stream_options={"include_usage": True},
                )
                async for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        tok = chunk.choices[0].delta.content
                        full_reply.append(tok)
                        yield f"data: {json.dumps({'type': 'token', 'content': tok})}\n\n"
                    if chunk.usage:
                        total_tokens = chunk.usage.total_tokens
                if total_tokens == 0:
                    total_tokens = max(1, len("".join(full_reply).split()))
                metrics_state["llm_tokens_total"] += total_tokens
                store.append(req.session_id, "assistant", "".join(full_reply))
                yield f"data: {json.dumps({'type': 'done', 'total_tokens': total_tokens})}\n\n"
            finally:
                await client.close()

        return StreamingResponse(_gen(), media_type="text/event-stream")

    @app.get("/v1/sessions/{session_id}")
    async def get_session(session_id: str) -> dict:
        return {"session_id": session_id, "messages": store.get_session(session_id)}

    # Exercise 3: /metrics
    @app.get("/metrics")
    async def metrics() -> dict:
        return metrics_state

    return app


# ----------------------------------------------------------------------
# Exercise 4: Async Integration Tests with httpx.AsyncClient
# ----------------------------------------------------------------------
async def run_integration_tests():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name
    app = create_exercise_app(db_path)

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            # 1. Test /v1/embed
            r_emb = await ac.post("/v1/embed", json={"texts": ["FastAPI", "OpenRouter"]})
            assert r_emb.status_code == 200
            emb_data = r_emb.json()
            assert emb_data["count"] == 2 and emb_data["dimension"] > 0
            print("[PASS] /v1/embed -> count:", emb_data["count"], "dim:", emb_data["dimension"])

            # 2. Test /v1/chat/stream SSE events
            events = []
            async with ac.stream("POST", "/v1/chat/stream", json={"session_id": "s1", "prompt": "Count 1 to 3."}) as r_stream:
                assert r_stream.status_code == 200
                async for line in r_stream.aiter_lines():
                    if line.startswith("data: "):
                        events.append(json.loads(line[6:]))
            assert events[-1]["type"] == "done"
            assert events[-1]["total_tokens"] > 0
            print("[PASS] /v1/chat/stream -> events:", len(events), "tokens:", events[-1]["total_tokens"])

            # 3. Test /v1/sessions/s1
            r_sess = await ac.get("/v1/sessions/s1")
            assert r_sess.status_code == 200 and len(r_sess.json()["messages"]) == 2
            print("[PASS] /v1/sessions/s1 -> messages:", len(r_sess.json()["messages"]))

            # 4. Test /metrics
            r_met = await ac.get("/metrics")
            assert r_met.status_code == 200 and r_met.json()["llm_tokens_total"] > 0
            print("[PASS] /metrics ->", r_met.json())
    finally:
        try:
            Path(db_path).unlink(missing_ok=True)
        except PermissionError:
            pass


if __name__ == "__main__":
    asyncio.run(run_integration_tests())
