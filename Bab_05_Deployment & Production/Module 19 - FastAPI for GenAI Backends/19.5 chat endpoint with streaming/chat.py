# src/routers/chat.py
from fastapi import APIRouter, Request, HTTPException, Depends, Security
from fastapi.responses import StreamingResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field, field_validator
from typing import Optional, AsyncGenerator, Literal
import json, time, asyncio, os

router = APIRouter()

# ── Pydantic models (inline for clarity) ─────────────────────────────────────
class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str

class ChatRequest(BaseModel):
    messages: list[Message]
    model: str = "openai/gpt-4o-mini"
    temperature: float = 0.7
    max_tokens: int = 1024
    system_prompt: Optional[str] = None
    stream: bool = False

    @field_validator("model")
    @classmethod
    def validate_model(cls, v: str) -> str:
        allowed = {
            "openai/gpt-4o-mini", "openai/gpt-4o",
            "anthropic/claude-sonnet-4.5", "anthropic/claude-haiku-4.5",
        }
        if v not in allowed:
            raise ValueError(f"Model must be one of {allowed}")
        return v

class ChatResponse(BaseModel):
    response: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float

# ── Auth dependency ───────────────────────────────────────────────────────────
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

async def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    valid_keys = set(os.environ.get("API_KEYS", "dev-key-123").split(","))
    if api_key not in valid_keys:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return api_key

# ── Non-streaming endpoint ────────────────────────────────────────────────────
@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    req: Request,
    api_key: str = Depends(verify_api_key),
) -> ChatResponse:
    start = time.perf_counter()
    client = req.app.state.openai
    api_messages = []
    if request.system_prompt:
        api_messages.append({"role": "system", "content": request.system_prompt})
    api_messages.extend({"role": m.role, "content": m.content} for m in request.messages)

    response = await client.chat.completions.create(
        model=request.model,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
        messages=api_messages,
    )
    usage = response.usage
    return ChatResponse(
        response=response.choices[0].message.content or "",
        model=request.model,
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
        latency_ms=round((time.perf_counter() - start) * 1000, 2),
    )

# ── Streaming endpoint (Server-Sent Events) ───────────────────────────────────
async def stream_chat_response(
    client,
    messages: list[dict],
    model: str,
    max_tokens: int,
    system_prompt: Optional[str],
) -> AsyncGenerator[str, None]:
    """
    Yield SSE-formatted events.
    Format: "data: {json}\n\n"
    Client reads: EventSource or fetch with ReadableStream
    """
    try:
        api_messages = []
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})
        api_messages.extend(messages)

        stream = await client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            messages=api_messages,
            stream=True,
            stream_options={"include_usage": True},
        )
        input_tokens, output_tokens = 0, 0
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                event = json.dumps({"type": "token", "content": chunk.choices[0].delta.content})
                yield f"data: {event}\n\n"
            if chunk.usage:
                input_tokens = chunk.usage.prompt_tokens
                output_tokens = chunk.usage.completion_tokens

        done_event = json.dumps({
            "type": "done",
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        })
        yield f"data: {done_event}\n\n"
    except Exception as e:
        error_event = json.dumps({"type": "error", "detail": str(e)})
        yield f"data: {error_event}\n\n"

@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    req: Request,
    api_key: str = Depends(verify_api_key),
) -> StreamingResponse:
    client = req.app.state.openai
    api_messages = [{"role": m.role, "content": m.content} for m in request.messages]
    return StreamingResponse(
        stream_chat_response(
            client=client,
            messages=api_messages,
            model=request.model,
            max_tokens=request.max_tokens,
            system_prompt=request.system_prompt,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable nginx buffering
            "Transfer-Encoding": "chunked",
        },
    )
