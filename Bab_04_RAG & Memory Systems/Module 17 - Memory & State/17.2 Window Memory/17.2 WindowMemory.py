import time
from dataclasses import dataclass, field
from typing import Literal


Role = Literal["user", "assistant"]


@dataclass
class Message:
    role: Role
    content: str
    timestamp: float = field(default_factory=time.time)


class WindowMemory:
    """Keep the most recent user-assistant messages within a turn limit."""

    def __init__(self, max_turns: int = 10) -> None:
        if max_turns < 0:
            raise ValueError("max_turns must be non-negative.")

        self.max_turns = max_turns
        self._messages: list[Message] = []

    def add(self, role: Role, content: str) -> None:
        if role not in ("user", "assistant"):
            raise ValueError(f"role must be 'user' or 'assistant', got {role!r}")

        self._messages.append(Message(role=role, content=content))
        max_messages = self.max_turns * 2
        if max_messages == 0:
            self._messages.clear()
        elif len(self._messages) > max_messages:
            self._messages = self._messages[-max_messages:]

    def get_messages(
        self,
        system_prompt: str | None = None,
    ) -> list[dict[str, str]]:
        """Return messages ready for an LLM API call."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.extend(
            {"role": message.role, "content": message.content}
            for message in self._messages
        )
        return messages

    def clear(self) -> None:
        self._messages.clear()

    def token_estimate(self, chars_per_token: float = 4.0) -> int:
        if chars_per_token <= 0:
            raise ValueError("chars_per_token must be greater than zero.")

        total_chars = sum(len(message.content) for message in self._messages)
        return int(total_chars / chars_per_token)

    def __len__(self) -> int:
        return len(self._messages)

    def __repr__(self) -> str:
        return f"WindowMemory(turns={len(self._messages) // 2}, max={self.max_turns})"


memory = WindowMemory(max_turns=3)
conversation = [
    ("user", "What is RAG?"),
    ("assistant", "RAG stands for Retrieval-Augmented Generation."),
    ("user", "How does it differ from fine-tuning?"),
    ("assistant", "Fine-tuning updates model weights; RAG retrieves at inference time."),
    ("user", "Which should I use for customer support?"),
    ("assistant", "RAG is better for dynamic or frequently updated knowledge bases."),
    ("user", "What about costs?"),
    ("assistant", "RAG has per-query retrieval costs; fine-tuning has upfront training costs."),
]

for role, content in conversation:
    memory.add(role, content)

print(repr(memory))
messages = memory.get_messages(system_prompt="You are a helpful AI assistant.")
print(f"API messages: {len(messages)}")
for message in messages:
    print(f" [{message['role']}] {message['content'][:60]}")
