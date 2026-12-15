"""Registro de eventos/auditoria do painel (quem fez o quê, quando).

Somente a área privada do time lê estes eventos (``docs/admin-area.md``).
Nunca grave segredos: chaves sensíveis são descartadas e textos são
truncados antes de persistir. A persistência segue o mesmo backend do
restante da Sophia (JSON/MongoDB/relacional/hybrid, ``bot/storage.py``).
"""

from __future__ import annotations

import json
import threading
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

_SENSITIVE = ("token", "secret", "password", "senha", "authorization", "cookie")
_MAX_TEXT = 300


def sanitize_details(details: Mapping[str, Any] | None) -> dict[str, Any]:
    """Detalhes seguros p/ auditoria: primitivos, truncados, sem segredos."""
    clean: dict[str, Any] = {}
    for key, value in (details or {}).items():
        name = str(key)
        if any(word in name.lower() for word in _SENSITIVE):
            continue
        if isinstance(value, bool) or value is None or isinstance(value, (int, float)):
            clean[name] = value
        elif isinstance(value, (list, tuple)):
            clean[name] = [str(item)[:_MAX_TEXT] for item in value[:20]]
        else:
            clean[name] = str(value)[:_MAX_TEXT]
    return clean


@dataclass(frozen=True)
class AuditEvent:
    """Um evento do painel/aplicação, imutável depois de registrado."""

    action: str
    actor_id: str = ""
    actor_name: str = ""
    guild_id: int | None = None
    details: dict[str, Any] = field(default_factory=dict)
    occurred_at: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds")
    )
    id: str = field(default_factory=lambda: uuid.uuid4().hex)

    def __post_init__(self) -> None:
        object.__setattr__(self, "details", sanitize_details(self.details))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "occurred_at": self.occurred_at,
            "actor_id": self.actor_id,
            "actor_name": self.actor_name,
            "action": self.action,
            "guild_id": str(self.guild_id) if self.guild_id is not None else None,
            "details": self.details,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AuditEvent:
        guild_id = data.get("guild_id")
        return cls(
            id=str(data.get("id") or uuid.uuid4().hex),
            occurred_at=str(data.get("occurred_at") or ""),
            actor_id=str(data.get("actor_id") or ""),
            actor_name=str(data.get("actor_name") or ""),
            action=str(data.get("action") or ""),
            guild_id=int(guild_id) if guild_id not in (None, "") else None,
            details=dict(data.get("details") or {}),
        )


class AuditEventRepository(Protocol):
    """Porta de persistência da auditoria (Repository)."""

    def append(self, event: AuditEvent) -> None: ...
    def list_recent(
        self, *, limit: int = 100, action: str | None = None,
        guild_id: int | None = None,
    ) -> list[AuditEvent]: ...
    def count(self) -> int: ...


def _filter_recent(
    events: list[AuditEvent], *, limit: int, action: str | None,
    guild_id: int | None,
) -> list[AuditEvent]:
    selected = [
        event for event in events
        if (action is None or event.action == action)
        and (guild_id is None or event.guild_id == guild_id)
    ]
    selected.sort(key=lambda e: (e.occurred_at, e.id), reverse=True)
    return selected[: max(1, min(int(limit), 500))]


class InMemoryAuditEventRepository:
    """Auditoria em memória (testes/desenvolvimento)."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []
        self._lock = threading.Lock()

    def append(self, event: AuditEvent) -> None:
        with self._lock:
            self._events.append(event)

    def list_recent(self, *, limit=100, action=None, guild_id=None):
        with self._lock:
            events = list(self._events)
        return _filter_recent(events, limit=limit, action=action, guild_id=guild_id)

    def count(self) -> int:
        with self._lock:
            return len(self._events)


class JsonFileAuditEventRepository:
    """Auditoria em JSON local (fallback da VM, mesmo padrão dos demais)."""

    def __init__(self, path: str | Path = "audit_events.json") -> None:
        self._path = Path(path)
        self._lock = threading.Lock()

    def _read(self) -> list[AuditEvent]:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(raw, list):
            return []
        return [AuditEvent.from_dict(item) for item in raw if isinstance(item, dict)]

    def append(self, event: AuditEvent) -> None:
        with self._lock:
            events = self._read()
            events.append(event)
            tmp = self._path.with_suffix(self._path.suffix + ".tmp")
            tmp.write_text(
                json.dumps([e.to_dict() for e in events], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            tmp.replace(self._path)

    def list_recent(self, *, limit=100, action=None, guild_id=None):
        with self._lock:
            events = self._read()
        return _filter_recent(events, limit=limit, action=action, guild_id=guild_id)

    def count(self) -> int:
        with self._lock:
            return len(self._read())
