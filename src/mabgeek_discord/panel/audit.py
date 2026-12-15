"""Auditoria do painel — implementação em ``bot/audit.py`` (sem ciclo).

Fica no pacote do bot para a fábrica de persistência (``bot/storage.py``)
usar o mesmo modelo nos backends JSON/MongoDB/relacional/hybrid.
"""

from ..bot.audit import (  # noqa: F401
    AuditEvent,
    AuditEventRepository,
    InMemoryAuditEventRepository,
    JsonFileAuditEventRepository,
    sanitize_details,
)
