import json
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal


Role = Literal["system", "user", "assistant"]


@dataclass
class PersistentSession:
    """Persist message history, entity facts, and summaries in SQLite."""

    db_path: str | Path
    session_id: str
    max_window: int = 20
    _conn: sqlite3.Connection = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.max_window < 0:
            raise ValueError("max_window must be non-negative.")

        self._conn = sqlite3.connect(self.db_path)
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS entities (
                session_id TEXT NOT NULL,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                attributes TEXT NOT NULL,
                updated_at REAL NOT NULL,
                PRIMARY KEY (session_id, name)
            );

            CREATE TABLE IF NOT EXISTS summaries (
                session_id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_messages_session
            ON messages (session_id, timestamp);
            """
        )
        self._conn.commit()

    def add_message(self, role: Role, content: str) -> None:
        if role not in ("system", "user", "assistant"):
            raise ValueError(f"Unsupported message role: {role!r}")

        self._conn.execute(
            """
            INSERT INTO messages (session_id, role, content, timestamp)
            VALUES (?, ?, ?, ?)
            """,
            (self.session_id, role, content, time.time()),
        )
        self._conn.commit()

    def get_recent_messages(self, n: int | None = None) -> list[dict[str, str]]:
        limit = self.max_window if n is None else n
        if limit < 0:
            raise ValueError("n must be non-negative.")

        rows = self._conn.execute(
            """
            SELECT role, content
            FROM messages
            WHERE session_id = ?
            ORDER BY timestamp DESC, id DESC
            LIMIT ?
            """,
            (self.session_id, limit),
        ).fetchall()
        rows.reverse()
        return [{"role": role, "content": content} for role, content in rows]

    def message_count(self) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) FROM messages WHERE session_id = ?",
            (self.session_id,),
        ).fetchone()
        return row[0]

    def upsert_entity(
        self,
        name: str,
        entity_type: str,
        attributes: dict[str, Any],
    ) -> None:
        row = self._conn.execute(
            """
            SELECT attributes
            FROM entities
            WHERE session_id = ? AND name = ?
            """,
            (self.session_id, name),
        ).fetchone()
        merged_attributes = json.loads(row[0]) if row else {}
        merged_attributes.update(attributes)

        self._conn.execute(
            """
            INSERT OR REPLACE INTO entities
                (session_id, name, type, attributes, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                self.session_id,
                name,
                entity_type,
                json.dumps(merged_attributes),
                time.time(),
            ),
        )
        self._conn.commit()

    def get_entities(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT name, type, attributes
            FROM entities
            WHERE session_id = ?
            ORDER BY name
            """,
            (self.session_id,),
        ).fetchall()
        return [
            {
                "name": name,
                "type": entity_type,
                "attributes": json.loads(attributes),
            }
            for name, entity_type, attributes in rows
        ]

    def save_summary(self, summary: str) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO summaries (session_id, content, updated_at)
            VALUES (?, ?, ?)
            """,
            (self.session_id, summary, time.time()),
        )
        self._conn.commit()

    def load_summary(self) -> str | None:
        row = self._conn.execute(
            "SELECT content FROM summaries WHERE session_id = ?",
            (self.session_id,),
        ).fetchone()
        return row[0] if row else None

    def close(self) -> None:
        self._conn.close()


def main() -> None:
    db_path = Path(__file__).with_name("session_memory.db")

    first_session = PersistentSession(db_path, session_id="user_alice_001")
    try:
        first_session.add_message(
            "user",
            "I'm building a RAG pipeline with LangChain.",
        )
        first_session.add_message(
            "assistant",
            "Great! What vector database are you planning to use?",
        )
        first_session.add_message(
            "user",
            "Probably ChromaDB for local development and Pinecone for production.",
        )
        first_session.upsert_entity(
            "Alice",
            "PERSON",
            {"project": "RAG pipeline", "stack": "LangChain"},
        )
        first_session.upsert_entity(
            "ChromaDB",
            "PRODUCT",
            {"use_case": "local development vector database"},
        )
        first_session.save_summary(
            "Alice is building a RAG pipeline using LangChain, "
            "ChromaDB locally, and Pinecone for production."
        )
    finally:
        first_session.close()

    resumed_session = PersistentSession(db_path, session_id="user_alice_001")
    try:
        print(f"Messages from previous session: {resumed_session.message_count()}")
        print(f"Summary: {resumed_session.load_summary()}")
        print(f"Entities: {resumed_session.get_entities()}")
        recent_messages = resumed_session.get_recent_messages(n=4)
        print(f"Recent messages: {len(recent_messages)}")
    finally:
        resumed_session.close()


if __name__ == "__main__":
    main()
