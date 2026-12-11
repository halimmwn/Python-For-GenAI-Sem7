# src/models/requests.py
import os
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal

DEFAULT_LLM_MODEL = "openai/gpt-4o-mini"
DEFAULT_EMBED_MODEL = "openai/text-embedding-3-small"

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=100_000)

class ChatRequest(BaseModel):
    messages: list[Message] = Field(..., min_length=1, max_length=100)
    model: str = Field(default=DEFAULT_LLM_MODEL)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=1, le=8192)
    system_prompt: Optional[str] = Field(default=None, max_length=10_000)
    stream: bool = False
    session_id: Optional[str] = Field(default=None, max_length=128)

    @field_validator("model")
    @classmethod
    def validate_model(cls, v: str) -> str:
        allowed = {
            DEFAULT_LLM_MODEL, "openai/gpt-4o",
            "anthropic/claude-sonnet-4.5", "anthropic/claude-haiku-4.5",
        }
        if v not in allowed:
            raise ValueError(f"Model must be one of {allowed}")
        return v

class RAGRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=5000)
    collection_name: str = Field(default="default")
    k: int = Field(default=5, ge=1, le=20)
    use_reranking: bool = False
    metadata_filter: Optional[dict] = None
    model: str = Field(default=DEFAULT_LLM_MODEL)

class EmbedRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=100)
    model: str = Field(default=DEFAULT_EMBED_MODEL)
