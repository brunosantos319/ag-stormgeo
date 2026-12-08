"""Small local memory primitives for learning and deterministic tests."""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
import re
from typing import Iterable

class MemoryKind(str, Enum):
    WORKING = "working"
    SEMANTIC = "semantic"
    EPISODIC = "episodic"
    PROCEDURAL = "procedural"

class MemorySharing(str, Enum):
    PRIVATE = "private"
    SHARED = "shared"

class MemoryScope(str, Enum):
    USER = "user"
    AGENT = "agent"
    ORGANIZATION = "organization"

class Retention(str, Enum):
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"

@dataclass(frozen=True)
class MemoryRecord:
    id: str
    content: str
    kind: MemoryKind
    scope: MemoryScope
    sharing: MemorySharing
    retention: Retention
    created_at: float
    expires_at: float | None = None
    importance: float = 0.5
    tags: tuple[str, ...] = ()

@dataclass
class WorkingMemory:
    """Volatile state for one task. It is never written to MemoryStore."""
    values: dict[str, str] = field(default_factory=dict)
    def set(self, key: str, value: str) -> None:
        self.values[key] = value
    def get(self, key: str) -> str | None:
        return self.values.get(key)
    def clear(self) -> None:
        self.values.clear()

class MemoryStore:
    """In-memory store with explicit extraction, scoped retrieval, and forgetting."""
    def __init__(self) -> None:
        self._records: dict[str, MemoryRecord] = {}
        self._next_id = 1

    def remember(self, content: str, *, kind: MemoryKind, scope: MemoryScope,
                 now: float, sharing: MemorySharing = MemorySharing.PRIVATE,
                 retention: Retention = Retention.LONG_TERM,
                 ttl_seconds: float | None = None, importance: float = 0.5,
                 tags: Iterable[str] = (), sensitive: bool = False) -> MemoryRecord | None:
        if not content.strip() or sensitive or kind is MemoryKind.WORKING:
            return None
        if retention is Retention.SHORT_TERM and (ttl_seconds is None or ttl_seconds <= 0):
            raise ValueError("short-term memories require a positive ttl_seconds")
        if retention is Retention.LONG_TERM and ttl_seconds is not None:
            raise ValueError("long-term memories cannot have a short-term ttl")
        expires_at = now + ttl_seconds if ttl_seconds is not None else None
        record = MemoryRecord(
            id=f"mem-{self._next_id}", content=content.strip(), kind=kind, scope=scope,
            sharing=sharing, retention=retention, created_at=now, expires_at=expires_at,
            importance=min(max(importance, 0.0), 1.0), tags=tuple(tags),
        )
        self._records[record.id] = record
        self._next_id += 1
        return record

    def extract(self, candidates: Iterable[dict[str, object]], *, now: float) -> list[MemoryRecord]:
        """Persist only explicitly confirmed, non-sensitive candidates."""
        extracted = []
        for candidate in candidates:
            if not candidate.get("confirmed") or candidate.get("sensitive"):
                continue
            content = str(candidate.get("content", ""))
            kind = MemoryKind(str(candidate.get("kind", MemoryKind.SEMANTIC.value)))
            scope = MemoryScope(str(candidate.get("scope", MemoryScope.AGENT.value)))
            retention = Retention(str(candidate.get("retention", Retention.LONG_TERM.value)))
            sharing = MemorySharing(str(candidate.get("sharing", MemorySharing.PRIVATE.value)))
            ttl = candidate.get("ttl_seconds")
            record = self.remember(
                content, kind=kind, scope=scope, now=now, sharing=sharing,
                retention=retention, ttl_seconds=float(ttl) if ttl is not None else None,
                importance=float(candidate.get("importance", 0.5)),
                tags=tuple(str(tag) for tag in candidate.get("tags", ())),
            )
            if record is not None:
                extracted.append(record)
        return extracted

    def retrieve(self, query: str, *, now: float, scope: MemoryScope | None = None,
                 kind: MemoryKind | None = None, sharing: MemorySharing | None = None,
                 limit: int = 5) -> list[MemoryRecord]:
        terms = set(re.findall(r"[\w-]+", query.casefold()))
        if not terms or limit <= 0:
            return []
        ranked = []
        for record in self._records.values():
            if record.expires_at is not None and record.expires_at <= now:
                continue
            if scope is not None and record.scope is not scope:
                continue
            if kind is not None and record.kind is not kind:
                continue
            if sharing is not None and record.sharing is not sharing:
                continue
            haystack = set(re.findall(r"[\w-]+", (record.content + " " + " ".join(record.tags)).casefold()))
            overlap = len(terms & haystack)
            if overlap:
                ranked.append((overlap / len(terms) + record.importance * 0.01, record))
        ranked.sort(key=lambda item: (item[0], item[1].created_at), reverse=True)
        return [record for _, record in ranked[:limit]]

    def summarize(self, query: str, *, now: float, max_chars: int = 240) -> str:
        if max_chars <= 0:
            return ""
        parts = []
        for record in self.retrieve(query, now=now):
            label = f"{record.scope.value}/{record.kind.value}"
            if record.sharing is MemorySharing.SHARED:
                label += "/shared"
            part = f"[{label}] {record.content}"
            prefix = " | " if parts else ""
            remaining = max_chars - len(" | ".join(parts)) - len(prefix)
            if remaining <= 0:
                break
            parts.append(prefix + part[:remaining])
            if len(parts[-1]) < len(prefix + part):
                break
        return " | ".join(parts)

    def forget(self, memory_id: str) -> bool:
        return self._records.pop(memory_id, None) is not None

    def forget_expired(self, *, now: float) -> int:
        expired = [key for key, record in self._records.items()
                   if record.expires_at is not None and record.expires_at <= now]
        for key in expired:
            del self._records[key]
        return len(expired)

    def all_records(self) -> tuple[MemoryRecord, ...]:
        return tuple(self._records.values())
