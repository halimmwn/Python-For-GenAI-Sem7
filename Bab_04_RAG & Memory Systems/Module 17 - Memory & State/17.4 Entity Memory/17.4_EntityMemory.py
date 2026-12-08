import json
import os
import re
from dataclasses import dataclass, field
from typing import Any, Literal

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


Role = Literal["user", "assistant"]


@dataclass
class Entity:
    name: str
    type: str
    attributes: dict[str, Any] = field(default_factory=dict)

    def update(self, new_attributes: dict[str, Any]) -> None:
        self.attributes.update(new_attributes)

    def to_context_string(self) -> str:
        if not self.attributes:
            return f"{self.name} ({self.type})"

        attributes = "; ".join(
            f"{key}: {value}" for key, value in self.attributes.items()
        )
        return f"{self.name} ({self.type}) - {attributes}"


class EntityMemory:
    """Extract entities from messages and retain their structured facts."""

    def __init__(self) -> None:
        self._entities: dict[str, Entity] = {}

    def extract_and_update(self, text: str, role: Role) -> list[str]:
        """Extract entities from a message and update the memory store."""
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            max_tokens=512,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": """Extract entities and their attributes from the message.
Return a JSON object with this structure:
{
  "entities": [
    {"name": "string", "type": "PERSON|ORG|PRODUCT|CONCEPT|PLACE", "attributes": {"key": "value"}}
  ]
}
Only include entities with at least one concrete attribute.""",
                },
                {"role": "user", "content": f"Role: {role}\n\n{text}"},
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("The entity extraction model returned an empty response.")

        data = json.loads(content)
        if not isinstance(data, dict) or not isinstance(data.get("entities"), list):
            raise ValueError('The extraction response must contain an "entities" list.')

        updated_entities = []
        for raw_entity in data["entities"]:
            if not isinstance(raw_entity, dict):
                raise ValueError("Each extracted entity must be a JSON object.")

            name = raw_entity.get("name")
            entity_type = raw_entity.get("type", "UNKNOWN")
            attributes = raw_entity.get("attributes", {})
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Each extracted entity must have a non-empty name.")
            if not isinstance(entity_type, str):
                raise ValueError("An entity type must be a string.")
            if not isinstance(attributes, dict):
                raise ValueError("Entity attributes must be a JSON object.")
            if not attributes:
                continue

            name = name.strip()
            if name in self._entities:
                self._entities[name].update(attributes)
            else:
                self._entities[name] = Entity(
                    name=name,
                    type=entity_type,
                    attributes=attributes,
                )
            updated_entities.append(name)

        return updated_entities

    def get_relevant_context(self, text: str) -> str:
        """Return stored facts for entities mentioned in the text."""
        mentioned_entities = [
            entity
            for name, entity in self._entities.items()
            if any(
                re.search(rf"\b{re.escape(alias)}\b", text, re.IGNORECASE)
                for alias in (
                    [name, name.split()[0]]
                    if entity.type.upper() == "PERSON"
                    else [name]
                )
            )
        ]
        if not mentioned_entities:
            return ""

        lines = ["Known context:"]
        lines.extend(
            f"- {entity.to_context_string()}" for entity in mentioned_entities
        )
        return "\n".join(lines)

    def get_all_entities(self) -> list[Entity]:
        return list(self._entities.values())


memory = EntityMemory()
messages = [
    (
        "I'm working with Alice Chen, our ML engineer. She's been building "
        "a RAG system using LangChain and ChromaDB."
    ),
    (
        "Alice prefers to use Claude for generation and "
        "text-embedding-3-small for embeddings."
    ),
    (
        "Our company, DataFlow AI, is a 12-person startup focused on "
        "enterprise RAG solutions."
    ),
]

for message in messages:
    updated = memory.extract_and_update(message, role="user")
    print(f"Updated entities: {updated}")

query = "What does Alice use for embeddings at DataFlow AI?"
context = memory.get_relevant_context(query)
print(f"\nEntity context for query:\n{context}")
