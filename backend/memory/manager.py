"""
Session Memory Manager — structured conversational memory backed by Redis.

Each session stores a bounded history of interactions with extracted metadata
(tables used, filters, intent) to enable context-aware follow-up queries.
"""

import json
import logging
import uuid
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

import redis

from backend.memory.redis_client import get_redis_client
from backend.config import settings

logger = logging.getLogger("aegisql.memory")

SESSION_KEY_PREFIX = "aegisql:session:"
MAX_HISTORY = 5
SESSION_TTL_SECONDS = 3600  # 1 hour


@dataclass
class Interaction:
    """A single query-response cycle within a session."""
    user_query: str
    generated_sql: str = ""
    validated_sql: str = ""
    tables_used: list[str] = field(default_factory=list)
    filters: dict[str, str] = field(default_factory=dict)
    timestamp: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Interaction":
        return cls(
            user_query=data.get("user_query", ""),
            generated_sql=data.get("generated_sql", ""),
            validated_sql=data.get("validated_sql", ""),
            tables_used=data.get("tables_used", []),
            filters=data.get("filters", {}),
            timestamp=data.get("timestamp", ""),
        )


@dataclass
class Session:
    """A conversational session with bounded history."""
    session_id: str
    history: list[Interaction] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "history": [i.to_dict() for i in self.history],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Session":
        return cls(
            session_id=data.get("session_id", ""),
            history=[Interaction.from_dict(i) for i in data.get("history", [])],
        )


class MemoryManager:
    """Manages session state in Redis with graceful fallback.

    If Redis is unavailable, all operations return sensible defaults
    and the system operates in stateless mode.
    """

    def __init__(self) -> None:
        self._client: redis.Redis | None = get_redis_client()
        if self._client:
            logger.info("MemoryManager initialized with Redis backend")
        else:
            logger.info("MemoryManager running in stateless mode (no Redis)")

    @property
    def is_available(self) -> bool:
        """Check if Redis is connected."""
        return self._client is not None

    def create_session(self) -> str:
        """Create a new session and return its ID."""
        session_id = str(uuid.uuid4())
        session = Session(session_id=session_id)

        if self._client:
            try:
                key = f"{SESSION_KEY_PREFIX}{session_id}"
                self._client.setex(key, SESSION_TTL_SECONDS, json.dumps(session.to_dict()))
                logger.info("Session created: %s", session_id)
            except Exception as e:
                logger.warning("Failed to create session in Redis: %s", e)

        return session_id

    def get_session(self, session_id: str) -> Session | None:
        """Retrieve a session by ID. Returns None if not found or Redis unavailable."""
        if not self._client:
            return None

        try:
            key = f"{SESSION_KEY_PREFIX}{session_id}"
            data = self._client.get(key)
            if data is None:
                return None
            return Session.from_dict(json.loads(data))
        except Exception as e:
            logger.warning("Failed to get session %s: %s", session_id, e)
            return None

    def append_interaction(
        self,
        session_id: str,
        user_query: str,
        generated_sql: str = "",
        validated_sql: str = "",
    ) -> None:
        """Append a new interaction to the session history.

        Automatically extracts metadata (tables, filters) from the SQL.
        Enforces the MAX_HISTORY bound by trimming oldest entries.
        """
        if not self._client:
            return

        try:
            session = self.get_session(session_id)
            if session is None:
                session = Session(session_id=session_id)

            interaction = Interaction(
                user_query=user_query,
                generated_sql=generated_sql,
                validated_sql=validated_sql,
                tables_used=_extract_tables(validated_sql or generated_sql),
                filters=_extract_filters(validated_sql or generated_sql),
                timestamp=datetime.now(timezone.utc).isoformat(),
            )

            session.history.append(interaction)

            # Enforce history limit
            if len(session.history) > MAX_HISTORY:
                session.history = session.history[-MAX_HISTORY:]

            key = f"{SESSION_KEY_PREFIX}{session_id}"
            self._client.setex(key, SESSION_TTL_SECONDS, json.dumps(session.to_dict()))
            logger.debug("Interaction appended to session %s", session_id)

        except Exception as e:
            logger.warning("Failed to append interaction to session %s: %s", session_id, e)

    def get_last_context(self, session_id: str, n: int = 3) -> list[Interaction]:
        """Return the last N interactions for a session.

        Returns an empty list if the session doesn't exist or Redis is unavailable.
        """
        session = self.get_session(session_id)
        if session is None:
            return []
        return session.history[-n:]

    def get_context_prompt_block(self, session_id: str) -> str:
        """Build a context block suitable for injection into LLM prompts.

        Returns an empty string if no context is available.
        """
        interactions = self.get_last_context(session_id, n=3)
        if not interactions:
            return ""

        lines = ["CONVERSATION CONTEXT (previous queries in this session):", ""]

        for i, interaction in enumerate(interactions, 1):
            lines.append(f"Turn {i}:")
            lines.append(f"  User query: {interaction.user_query}")
            if interaction.validated_sql:
                lines.append(f"  SQL executed: {interaction.validated_sql}")
            if interaction.tables_used:
                lines.append(f"  Tables used: {', '.join(interaction.tables_used)}")
            if interaction.filters:
                filters_str = ", ".join(f"{k}={v}" for k, v in interaction.filters.items())
                lines.append(f"  Active filters: {filters_str}")
            lines.append("")

        lines.append(
            "Use this context to understand follow-up queries. "
            "If the user's new question references prior results or modifies a previous query, "
            "build upon the previous SQL. Always generate a complete, standalone SQL query."
        )

        return "\n".join(lines)

    def delete_session(self, session_id: str) -> None:
        """Delete a session from Redis."""
        if not self._client:
            return
        try:
            key = f"{SESSION_KEY_PREFIX}{session_id}"
            self._client.delete(key)
            logger.info("Session deleted: %s", session_id)
        except Exception as e:
            logger.warning("Failed to delete session %s: %s", session_id, e)


# ── Metadata Extraction Helpers ───────────────────────────────────────


def _extract_tables(sql: str) -> list[str]:
    """Extract table names from FROM and JOIN clauses."""
    if not sql:
        return []
    tables: list[str] = []
    for pattern in [r"\bFROM\s+(\w+)", r"\bJOIN\s+(\w+)"]:
        tables.extend(re.findall(pattern, sql, re.IGNORECASE))
    # Deduplicate while preserving order
    seen: set[str] = set()
    result: list[str] = []
    for t in tables:
        low = t.lower()
        if low not in seen:
            seen.add(low)
            result.append(low)
    return result


def _extract_filters(sql: str) -> dict[str, str]:
    """Best-effort extraction of WHERE clause filters.

    Returns a dict of column -> condition for simple equality and
    comparison filters. Complex expressions are not parsed.
    """
    if not sql:
        return {}

    filters: dict[str, str] = {}

    # Match simple patterns: column = 'value', column > value, etc.
    where_match = re.search(r"\bWHERE\b(.+?)(?:\bGROUP\b|\bORDER\b|\bLIMIT\b|\bHAVING\b|$)", sql, re.IGNORECASE | re.DOTALL)
    if not where_match:
        return filters

    where_clause = where_match.group(1)

    # Extract column op value patterns
    conditions = re.findall(
        r"(\w+(?:\.\w+)?)\s*(=|!=|<>|>=|<=|>|<|LIKE|IN)\s*([^,\s)]+(?:\s*,\s*[^,\s)]+)*)",
        where_clause,
        re.IGNORECASE,
    )

    for col, op, val in conditions:
        col_clean = col.strip().split(".")[-1].lower()
        filters[col_clean] = f"{op} {val.strip()}"

    return filters
