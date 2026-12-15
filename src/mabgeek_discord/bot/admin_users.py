"""Usuários próprios da administração do time (usuário + senha individual).

Correção do Dohko: além do SSO Discord, cada membro do time acessa a
área de administração com **usuário e senha próprios** — nada de senha
compartilhada e **nenhuma senha em texto puro em lugar nenhum**: só o
hash PBKDF2-HMAC-SHA256 (stdlib) com salt aleatório por usuário e
iterações altas, verificado em tempo constante.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
_PBKDF2_ITERATIONS = 600_000  # recomendação OWASP p/ PBKDF2-HMAC-SHA256
_MIN_PASSWORD = 12
ADMIN_COOKIE_NAME = "sophia_admin_session"

# RBAC: usuário -> perfil -> permissões por funcionalidade.
PERMISSIONS = ("dashboard.view", "events.view", "users.manage")
PROFILES: dict[str, frozenset[str]] = {
    "admin": frozenset(PERMISSIONS),
    "operator": frozenset({"dashboard.view", "events.view"}),
    "auditor": frozenset({"events.view"}),
    "viewer": frozenset({"dashboard.view"}),
}


def validate_profile(profile: str) -> str:
    name = (profile or "").strip().lower()
    if name not in PROFILES:
        raise AdminUserError(
            f"Perfil inválido: {profile!r} (use {'/'.join(PROFILES)})")
    return name


def permissions_for(profile: str) -> frozenset[str]:
    return PROFILES.get((profile or "").strip().lower(), frozenset())


class AdminUserError(ValueError):
    """Usuário/senha inválidos para cadastro ou troca (HTTP 400)."""


def validate_username(username: str) -> str:
    name = (username or "").strip().lower()
    if not _USERNAME_RE.match(name):
        raise AdminUserError(
            "Usuário inválido: use 3–64 caracteres minúsculos, números, "
            "ponto, hífen ou sublinhado."
        )
    return name


def hash_password(password: str) -> str:
    """Hash forte com salt por usuário: ``pbkdf2_sha256$iter$salt$hash``."""
    if len(password or "") < _MIN_PASSWORD:
        raise AdminUserError(
            f"A senha precisa ter pelo menos {_MIN_PASSWORD} caracteres."
        )
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS
    )
    return "$".join((
        "pbkdf2_sha256", str(_PBKDF2_ITERATIONS),
        base64.b64encode(salt).decode(), base64.b64encode(digest).decode(),
    ))


def verify_password(password: str, stored: str) -> bool:
    """Verificação em tempo constante; formato inválido = senha errada."""
    try:
        scheme, iterations, salt_b64, digest_b64 = stored.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        digest = hashlib.pbkdf2_hmac(
            "sha256", (password or "").encode("utf-8"), salt, int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest, expected)


# Hash descartável p/ usuário inexistente: mesmo custo de verificação,
# sem revelar se o usuário existe.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(24))


@dataclass(frozen=True)
class AdminUser:
    """Conta individual de um membro do time (só hash, nunca a senha)."""

    username: str
    password_hash: str = field(repr=False)
    disabled: bool = False
    profile: str = "admin"
    created_at: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat(timespec="seconds")
    )
    created_by: str = ""

    def public_dict(self) -> dict[str, Any]:
        """Visão segura p/ API: sem hash, sem senha."""
        return {
            "username": self.username,
            "disabled": self.disabled,
            "profile": self.profile,
            "permissions": sorted(permissions_for(self.profile)),
            "created_at": self.created_at,
            "created_by": self.created_by,
        }

    def to_dict(self) -> dict[str, Any]:
        return {**self.public_dict(), "password_hash": self.password_hash}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AdminUser:
        return cls(
            username=str(data["username"]),
            password_hash=str(data["password_hash"]),
            disabled=bool(data.get("disabled", False)),
            profile=str(data.get("profile") or "admin"),
            created_at=str(data.get("created_at") or ""),
            created_by=str(data.get("created_by") or ""),
        )


class AdminUserRepository(Protocol):
    def get(self, username: str) -> AdminUser | None: ...
    def save(self, user: AdminUser) -> None: ...
    def delete(self, username: str) -> bool: ...
    def list_all(self) -> list[AdminUser]: ...


class InMemoryAdminUserRepository:
    def __init__(self) -> None:
        self._users: dict[str, AdminUser] = {}
        self._lock = threading.Lock()

    def get(self, username):
        with self._lock:
            return self._users.get(username)

    def save(self, user):
        with self._lock:
            self._users[user.username] = user

    def delete(self, username):
        with self._lock:
            return self._users.pop(username, None) is not None

    def list_all(self):
        with self._lock:
            return sorted(self._users.values(), key=lambda u: u.username)


class JsonFileAdminUserRepository:
    """Contas admin em JSON local (só hashes; proteja o arquivo: chmod 600)."""

    def __init__(self, path: str | Path = "admin_users.json") -> None:
        self._path = Path(path)
        self._lock = threading.Lock()

    def _read(self) -> dict[str, AdminUser]:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(raw, list):
            return {}
        return {
            user.username: user
            for user in (AdminUser.from_dict(i) for i in raw if isinstance(i, dict))
        }

    def _write(self, users: dict[str, AdminUser]) -> None:
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(
            json.dumps([u.to_dict() for u in users.values()],
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        tmp.replace(self._path)

    def get(self, username):
        with self._lock:
            return self._read().get(username)

    def save(self, user):
        with self._lock:
            users = self._read()
            users[user.username] = user
            self._write(users)

    def delete(self, username):
        with self._lock:
            users = self._read()
            if users.pop(username, None) is None:
                return False
            self._write(users)
            return True

    def list_all(self):
        with self._lock:
            return sorted(self._read().values(), key=lambda u: u.username)


# --- cookie de sessão admin assinado (HMAC com o segredo de sessão) ---------

def sign_admin_session(secret: str, session_id: str, username: str,
                       expires_at: int) -> str:
    payload = base64.urlsafe_b64encode(json.dumps(
        {"sid": session_id, "u": username, "exp": expires_at},
        separators=(",", ":")).encode()).decode().rstrip("=")
    signature = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def verify_admin_session(secret: str, token: str | None, *, now: int) -> dict | None:
    if not token or "." not in token:
        return None
    payload, _, signature = token.rpartition(".")
    expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict) or int(data.get("exp") or 0) <= now:
        return None
    return data
