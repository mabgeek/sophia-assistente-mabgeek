"""Sessões do painel no servidor (memória do processo).

O cookie guarda só o ``session_id`` assinado (ver ``sso/session.py``). O
access token do Discord fica **somente aqui, no back-end**, para listar os
servidores do usuário com dados frescos — nunca vai para o navegador, para
logs ou para disco. Reiniciar o painel encerra as sessões (novo login).
"""

from __future__ import annotations

import hmac
import secrets
import threading
import time
from dataclasses import dataclass, field


@dataclass
class PanelSession:
    """Estado server-side de um login no painel."""

    session_id: str
    user_id: str
    access_token: str = field(repr=False)
    expires_at: int = 0
    profile: str = ""  # RBAC do login usuário/senha do time
    csrf_token: str = field(default_factory=lambda: secrets.token_urlsafe(32), repr=False)

    def is_expired(self, now: int) -> bool:
        return now >= self.expires_at

    def check_csrf(self, presented: str | None) -> bool:
        return bool(presented) and hmac.compare_digest(presented, self.csrf_token)


class PanelSessionStore:
    """Repository em memória das sessões do painel (thread-safe)."""

    def __init__(self) -> None:
        self._sessions: dict[str, PanelSession] = {}
        self._lock = threading.Lock()

    def create(
        self,
        *,
        session_id: str,
        user_id: str,
        access_token: str,
        expires_at: int,
    ) -> PanelSession:
        session = PanelSession(
            session_id=session_id,
            user_id=user_id,
            access_token=access_token,
            expires_at=expires_at,
        )
        with self._lock:
            self._sessions[session_id] = session
        return session

    def get(self, session_id: str, *, now: int | None = None) -> PanelSession | None:
        current = int(time.time()) if now is None else now
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            if session.is_expired(current):
                del self._sessions[session_id]
                return None
            return session

    def delete(self, session_id: str) -> bool:
        with self._lock:
            return self._sessions.pop(session_id, None) is not None
