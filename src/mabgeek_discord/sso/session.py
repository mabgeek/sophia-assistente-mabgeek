"""Sessão segura: token assinado (HMAC-SHA256) em cookie HttpOnly.

O cookie carrega usuário + validade + ``sid`` e a assinatura com
SOPHIA_SESSION_SECRET impede adulteração. O estado autoritativo (e os
tokens do Discord, criptografados) fica no servidor
(``panel/sessions.py``); o cookie é renovado a cada uso válido, rolando
a validade por mais 7 dias. Access/refresh token nunca vão ao cookie.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time

from .config import SESSION_COOKIE_NAME, STATE_COOKIE_NAME, SsoConfig
from .domain import DiscordUser, Session


class InvalidSessionError(RuntimeError):
    """Cookie de sessão ausente, adulterado ou expirado."""


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _sign(secret: str, payload: str) -> str:
    digest = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    return _b64encode(digest)


class SessionCodec:
    """Serializa/assina e valida a sessão e o state anti-CSRF do OAuth2."""

    def __init__(self, config: SsoConfig) -> None:
        self._config = config

    # --- state (anti-CSRF) -------------------------------------------------
    def sign_state(self, nonce: str) -> str:
        return f"{nonce}.{_sign(self._config.session_secret, 'state:' + nonce)}"

    def verify_state(self, state: str | None) -> bool:
        if not state or "." not in state:
            return False
        nonce, signature = state.rsplit(".", 1)
        expected = _sign(self._config.session_secret, "state:" + nonce)
        return hmac.compare_digest(signature, expected)

    # --- sessão ------------------------------------------------------------
    def encode(
        self, user: DiscordUser, *, now: int | None = None, session_id: str | None = None
    ) -> tuple[str, Session]:
        issued = int(time.time()) if now is None else now
        session = Session(
            user=user,
            issued_at=issued,
            expires_at=issued + self._config.session_ttl_seconds,
            session_id=session_id or secrets.token_urlsafe(32),
        )
        return self.encode_session(session), session

    def encode_session(self, session: Session) -> str:
        """Assina a sessão (usado no login e na renovação rolante do cookie)."""
        user = session.user
        payload = _b64encode(
            json.dumps(
                {
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "global_name": user.global_name,
                        "avatar": user.avatar,
                        "discriminator": user.discriminator,
                    },
                    "iat": session.issued_at,
                    "exp": session.expires_at,
                    "sid": session.session_id,
                },
                separators=(",", ":"),
            ).encode()
        )
        return f"{payload}.{_sign(self._config.session_secret, payload)}"

    def decode(
        self, token: str | None, *, now: int | None = None,
        allow_expired: bool = False,
    ) -> Session:
        if not token or "." not in token:
            raise InvalidSessionError("Sessão ausente.")
        payload, signature = token.rsplit(".", 1)
        expected = _sign(self._config.session_secret, payload)
        if not hmac.compare_digest(signature, expected):
            raise InvalidSessionError("Assinatura de sessão inválida.")
        try:
            data = json.loads(_b64decode(payload))
            session = Session(
                user=DiscordUser.from_dict(data["user"]),
                issued_at=int(data["iat"]),
                expires_at=int(data["exp"]),
                session_id=str(data.get("sid", "")),
            )
        except (ValueError, KeyError, TypeError) as exc:
            raise InvalidSessionError("Sessão malformada.") from exc
        current = int(time.time()) if now is None else now
        if session.is_expired(current) and not allow_expired:
            raise InvalidSessionError("Sessão expirada.")
        return session

    # --- cookies -----------------------------------------------------------
    def session_cookie(
        self, token: str, *, max_age: int | None = None,
        secure: bool | None = None,
    ) -> str:
        return self._cookie(
            SESSION_COOKIE_NAME, token,
            self._config.session_ttl_seconds if max_age is None else max_age,
            secure=secure,
        )

    def state_cookie(self, state: str, *, secure: bool | None = None) -> str:
        return self._cookie(
            STATE_COOKIE_NAME, state, 600, secure=secure
        )  # 10 min p/ concluir o login

    def clear_session_cookie(self, *, secure: bool | None = None) -> str:
        return self._cookie(SESSION_COOKIE_NAME, "", 0, secure=secure)

    def clear_state_cookie(self, *, secure: bool | None = None) -> str:
        return self._cookie(STATE_COOKIE_NAME, "", 0, secure=secure)

    def _cookie(
        self, name: str, value: str, max_age: int,
        *, secure: bool | None = None,
    ) -> str:
        parts = [f"{name}={value}", "Path=/", f"Max-Age={max_age}", "HttpOnly", "SameSite=Lax"]
        if self._config.cookie_secure_for() if secure is None else secure:
            parts.append("Secure")
        return "; ".join(parts)


def read_cookie(cookie_header: str | None, name: str) -> str | None:
    """Extrai um cookie do cabeçalho Cookie (sem framework)."""
    if not cookie_header:
        return None
    for part in cookie_header.split(";"):
        key, _, value = part.strip().partition("=")
        if key == name:
            return value or None
    return None
