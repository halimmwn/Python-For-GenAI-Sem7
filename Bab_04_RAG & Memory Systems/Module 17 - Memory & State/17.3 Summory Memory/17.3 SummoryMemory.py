import os
from dataclasses import dataclass
from typing import Literal

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()
client = Anthropic(
    api_key=os.environ.get("XKIRO_API_KEY"),
    base_url="https://api.xkiro.com",
)


Role = Literal["user", "assistant"]


@dataclass
class Message:
    role: Role
    content: str


class SummaryMemory:
    """Keep recent messages and summarize older conversation context."""

    def __init__(
        self,
        max_recent_turns: int = 6,
        summary_model: str = "claude-haiku-4-5",
    ) -> None:
        if max_recent_turns < 1:
            raise ValueError("max_recent_turns must be at least 1.")

        self.max_recent = max_recent_turns
        self.summary_model = summary_model
        self._recent: list[Message] = []
        self._summary = ""

    def add(self, role: Role, content: str) -> None:
        if role not in ("user", "assistant"):
            raise ValueError(f"role must be 'user' or 'assistant', got {role!r}")

        self._recent.append(Message(role=role, content=content))
        max_messages = self.max_recent * 2
        if len(self._recent) > max_messages:
            excess_messages = len(self._recent) - max_messages
            compress_count = ((excess_messages + 1) // 2) * 2
            to_compress = self._recent[:compress_count]
            self._recent = self._recent[compress_count:]
            self._summary = self._compress(to_compress)

    def _compress(self, messages: list[Message]) -> str:
        """Summarize messages into a concise paragraph."""
        conversation = "\n".join(
            f"{message.role.upper()}: {message.content}"
            for message in messages
        )
        previous_summary = (
            f"Previous summary:\n{self._summary}\n\n" if self._summary else ""
        )
        prompt = f"""Summarize this conversation segment concisely in 2-3 sentences.
Preserve key facts, decisions, and user preferences. Omit pleasantries.
{previous_summary}Conversation segment:
{conversation}"""
        response = client.messages.create(
            model=self.summary_model,
            max_tokens=256,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text.strip()

    def get_messages(
        self,
        system_prompt: str = "",
    ) -> list[dict[str, str]]:
        """Build API messages with the summary added to the system prompt."""
        messages = []
        effective_system = system_prompt
        if self._summary:
            effective_system += f"\n\nConversation summary so far:\n{self._summary}"
        if effective_system:
            messages.append(
                {"role": "system", "content": effective_system.strip()}
            )
        messages.extend(
            {"role": message.role, "content": message.content}
            for message in self._recent
        )
        return messages

    def stats(self) -> dict[str, int | bool]:
        return {
            "recent_messages": len(self._recent),
            "summary_chars": len(self._summary),
            "has_summary": bool(self._summary),
        }
