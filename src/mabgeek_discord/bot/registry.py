"""Cadastros e controle de acesso (RBAC) da Sophia — entidades e repositories.

Modelo (docs/data-model.md): **Usuário** de administração (login
usuário/senha em ``bot/admin_users.py``, senha só como hash PBKDF2) tem
**perfil**; **perfil** tem **permissões**; **permissão** libera
**funcionalidades**. Aqui ficam o catálogo RBAC (perfis/permissões/
funcionalidades como entidades persistidas), o **membro do time de
desenvolvimento** (cadastro organizacional: nome, papel/função, contatos
de trabalho e IDs Discord/GitHub/Slack/Trello) e as demais entidades do
MER: usuário Discord do painel, sessão, template e agendamento de embed.
Evento/auditoria é ``bot/audit.py``.

Camadas (Ports & Adapters): entidades puras + repositories em memória,
JSON local (fallback), MongoDB e relacional — a fábrica em
``bot/storage.py`` escolhe o backend só por variáveis de ambiente.
Nenhum segredo aqui: senha só como hash, token só criptografado/hash.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import threading
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any

_SNOWFLAKE_RE = re.compile(r"^[0-9]{5,25}$")
_CODE_RE = re.compile(r"^[a-z][a-z0-9_.-]*$")
_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,63}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_EVENT_TYPE_RE = re.compile(r"^[a-z][a-z0-9_]*$")

#: Campos de data: ISO-8601 em JSON/SQL, ``datetime`` no MongoDB (TTL etc.).
DATE_FIELDS = frozenset(
    {
        "created_at", "updated_at", "issued_at", "expires_at",
        "first_login_at", "last_login_at", "run_at", "last_run_at",
        "last_used_at", "revoked_at",
    }
)


def now_iso() -> str:
    """Agora em UTC, ISO-8601 (formato gravado em JSON/SQL)."""
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _iso(value: Any) -> str | None:
    """Normaliza datetime/ISO para texto ISO-8601 UTC (ou None)."""
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
    return str(value)


def _optional_text(value: Any) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text or None


def _snowflake_text(value: Any, label: str, *, required: bool = True) -> str | None:
    text = _optional_text(value)
    if text is None:
        if required:
            raise ValueError(f"{label} é obrigatório (snowflake do Discord).")
        return None
    if not _SNOWFLAKE_RE.match(text):
        raise ValueError(f"{label} deve ser snowflake do Discord (só dígitos): {value!r}")
    return text


def _code(value: Any, label: str) -> str:
    text = str(value or "").strip().lower()
    if not _CODE_RE.match(text):
        raise ValueError(f"{label} inválido: {value!r} (minúsculas, dígitos, . _ -)")
    return text


def _codes(values: Iterable[Any] | None, label: str) -> tuple[str, ...]:
    seen: list[str] = []
    for value in values or ():
        code = _code(value, label)
        if code not in seen:
            seen.append(code)
    return tuple(seen)


def new_id(prefix: str) -> str:
    """ID interno curto e único (não é snowflake)."""
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


class TeamRole(str, Enum):
    """Papel/função no time de desenvolvimento."""

    TECH_LEADER = "tech_leader"
    DEVELOPER = "developer"
    PROJECT_MANAGER = "project_manager"
    PRODUCT_OWNER = "product_owner"
    DESIGNER = "designer"
    QA = "qa"
    DEVOPS = "devops"
    OTHER = "other"


class PanelAccess(str, Enum):
    """Acesso à área privada (time) do painel."""

    NONE = "none"
    VIEWER = "viewer"
    ADMIN = "admin"


# --- Entidades ----------------------------------------------------------------


@dataclass(frozen=True)
class TeamMember:
    """Membro do time de desenvolvimento (cadastro organizacional).

    Só dados de trabalho: nome, papel/função, contatos e IDs externos.
    Nada de dado pessoal sensível nem segredo.
    """

    id: str
    name: str
    role: TeamRole = TeamRole.DEVELOPER
    panel_access: PanelAccess = PanelAccess.NONE
    active: bool = True
    work_email: str | None = None
    discord_user_id: str | None = None
    github_login: str | None = None
    slack_user_id: str | None = None
    trello_username: str | None = None
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        if not self.id.strip() or not self.name.strip():
            raise ValueError("membro do time precisa de id e nome.")
        if self.work_email and not _EMAIL_RE.match(self.work_email):
            raise ValueError(f"work_email inválido: {self.work_email!r}")
        _snowflake_text(self.discord_user_id, "discord_user_id", required=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "role": self.role.value,
            "panel_access": self.panel_access.value, "active": self.active,
            "work_email": self.work_email,
            "discord_user_id": self.discord_user_id,
            "github_login": self.github_login,
            "slack_user_id": self.slack_user_id,
            "trello_username": self.trello_username,
            "created_at": self.created_at, "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TeamMember:
        return cls(
            id=str(data["id"]), name=str(data["name"]),
            role=TeamRole(str(data.get("role", "developer"))),
            panel_access=PanelAccess(str(data.get("panel_access", "none"))),
            active=bool(data.get("active", True)),
            work_email=_optional_text(data.get("work_email")),
            discord_user_id=_optional_text(data.get("discord_user_id")),
            github_login=_optional_text(data.get("github_login")),
            slack_user_id=_optional_text(data.get("slack_user_id")),
            trello_username=_optional_text(data.get("trello_username")),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


@dataclass(frozen=True)
class Feature:
    """Funcionalidade liberável (ex.: ``dashboard.view``)."""

    id: str  # código estável, ex.: "guild_config.edit"
    name: str
    description: str = ""
    category_id: str | None = None
    menu_id: str | None = None
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código da funcionalidade")
        if self.category_id:
            _code(self.category_id, "categoria")
        if self.menu_id:
            _code(self.menu_id, "menu")
        if not self.name.strip():
            raise ValueError("funcionalidade precisa de nome.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "description": self.description,
            "category_id": self.category_id, "menu_id": self.menu_id,
            "active": self.active, "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Feature:
        return cls(
            id=str(data["id"]), name=str(data["name"]),
            description=str(data.get("description", "")),
            category_id=_optional_text(data.get("category_id")),
            menu_id=_optional_text(data.get("menu_id")),
            active=bool(data.get("active", True)),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


@dataclass(frozen=True)
class Permission:
    """Permissão: conjunto de funcionalidades que ela libera."""

    id: str  # código estável, ex.: "panel.edit"
    name: str
    feature_ids: tuple[str, ...] = ()
    description: str = ""
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código da permissão")
        _codes(self.feature_ids, "funcionalidade")
        if not self.name.strip():
            raise ValueError("permissão precisa de nome.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name,
            "feature_ids": list(self.feature_ids),
            "description": self.description, "active": self.active,
            "created_at": self.created_at, "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Permission:
        return cls(
            id=str(data["id"]), name=str(data["name"]),
            feature_ids=_codes(data.get("feature_ids"), "funcionalidade"),
            description=str(data.get("description", "")),
            active=bool(data.get("active", True)),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


@dataclass(frozen=True)
class Profile:
    """Perfil (papel RBAC): conjunto de permissões atribuível a usuários."""

    id: str  # código estável, ex.: "admin"
    name: str
    permission_ids: tuple[str, ...] = ()
    description: str = ""
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código do perfil")
        _codes(self.permission_ids, "permissão")
        if not self.name.strip():
            raise ValueError("perfil precisa de nome.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name,
            "permission_ids": list(self.permission_ids),
            "description": self.description, "active": self.active,
            "created_at": self.created_at, "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Profile:
        return cls(
            id=str(data["id"]), name=str(data["name"]),
            permission_ids=_codes(data.get("permission_ids"), "permissão"),
            description=str(data.get("description", "")),
            active=bool(data.get("active", True)),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


@dataclass(frozen=True)
class DiscordUserRecord:
    """Identidade Discord que fez login no painel (SSO identify/guilds)."""

    user_id: str
    username: str
    global_name: str | None = None
    avatar: str | None = None
    first_login_at: str = field(default_factory=now_iso)
    last_login_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _snowflake_text(self.user_id, "user_id")
        if not self.username.strip():
            raise ValueError("usuário Discord precisa de username.")

    @property
    def id(self) -> str:  # chave do repository
        return self.user_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "user_id": self.user_id, "username": self.username,
            "global_name": self.global_name, "avatar": self.avatar,
            "first_login_at": self.first_login_at,
            "last_login_at": self.last_login_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DiscordUserRecord:
        return cls(
            user_id=str(data["user_id"]), username=str(data["username"]),
            global_name=_optional_text(data.get("global_name")),
            avatar=_optional_text(data.get("avatar")),
            first_login_at=_iso(data.get("first_login_at")) or now_iso(),
            last_login_at=_iso(data.get("last_login_at")) or now_iso(),
        )


@dataclass(frozen=True)
class PanelSessionRecord:
    """Sessão persistida do painel (proposta; hoje as sessões são em memória).

    Guarda só o **hash** do session_id/CSRF e, se houver, o access token do
    Discord **criptografado** no app — nunca texto puro.
    """

    session_id_hash: str
    user_id: str
    issued_at: str
    expires_at: str
    csrf_token_hash: str = ""
    access_token_ciphertext: str | None = None

    def __post_init__(self) -> None:
        if not self.session_id_hash.strip():
            raise ValueError("sessão precisa do hash do session_id.")
        _snowflake_text(self.user_id, "user_id")

    @property
    def id(self) -> str:
        return self.session_id_hash

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id_hash": self.session_id_hash, "user_id": self.user_id,
            "issued_at": self.issued_at, "expires_at": self.expires_at,
            "csrf_token_hash": self.csrf_token_hash,
            "access_token_ciphertext": self.access_token_ciphertext,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PanelSessionRecord:
        return cls(
            session_id_hash=str(data["session_id_hash"]),
            user_id=str(data["user_id"]),
            issued_at=_iso(data.get("issued_at")) or now_iso(),
            expires_at=_iso(data.get("expires_at")) or now_iso(),
            csrf_token_hash=str(data.get("csrf_token_hash", "")),
            access_token_ciphertext=_optional_text(
                data.get("access_token_ciphertext")
            ),
        )


@dataclass(frozen=True)
class EmbedTemplate:
    """Template de embed reutilizável (payload sem URL de webhook)."""

    id: str
    name: str
    payload: dict[str, Any]
    guild_id: str | None = None
    owner_user_id: str | None = None
    variables: tuple[str, ...] = ()
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        if not self.id.strip() or not self.name.strip():
            raise ValueError("template precisa de id e nome.")
        if not isinstance(self.payload, dict):
            raise ValueError("payload do template deve ser um objeto JSON.")
        _snowflake_text(self.guild_id, "guild_id", required=False)
        _snowflake_text(self.owner_user_id, "owner_user_id", required=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "payload": dict(self.payload),
            "guild_id": self.guild_id, "owner_user_id": self.owner_user_id,
            "variables": list(self.variables),
            "created_at": self.created_at, "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EmbedTemplate:
        return cls(
            id=str(data["id"]), name=str(data["name"]),
            payload=dict(data.get("payload") or {}),
            guild_id=_optional_text(data.get("guild_id")),
            owner_user_id=_optional_text(data.get("owner_user_id")),
            variables=tuple(str(v) for v in data.get("variables") or ()),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


@dataclass(frozen=True)
class ScheduledMessage:
    """Agendamento de embed (destino é canal; envio pelo bot, sem webhook)."""

    id: str
    name: str
    run_at: str
    payload: dict[str, Any]
    recurrence: str = "once"
    enabled: bool = True
    guild_id: str | None = None
    channel_id: str | None = None
    template_id: str | None = None
    last_run_at: str | None = None
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        if not self.id.strip() or not self.name.strip():
            raise ValueError("agendamento precisa de id e nome.")
        if self.recurrence not in ("once", "daily", "weekly"):
            raise ValueError(f"recurrence inválida: {self.recurrence!r}")
        if not isinstance(self.payload, dict):
            raise ValueError("payload do agendamento deve ser um objeto JSON.")
        _snowflake_text(self.guild_id, "guild_id", required=False)
        _snowflake_text(self.channel_id, "channel_id", required=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "run_at": self.run_at,
            "payload": dict(self.payload), "recurrence": self.recurrence,
            "enabled": self.enabled, "guild_id": self.guild_id,
            "channel_id": self.channel_id, "template_id": self.template_id,
            "last_run_at": self.last_run_at,
            "created_at": self.created_at, "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScheduledMessage:
        return cls(
            id=str(data["id"]), name=str(data["name"]),
            run_at=_iso(data.get("run_at")) or now_iso(),
            payload=dict(data.get("payload") or {}),
            recurrence=str(data.get("recurrence", "once")),
            enabled=bool(data.get("enabled", True)),
            guild_id=_optional_text(data.get("guild_id")),
            channel_id=_optional_text(data.get("channel_id")),
            template_id=_optional_text(data.get("template_id")),
            last_run_at=_iso(data.get("last_run_at")),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


# --- Modelo empresa/categoria/menu/token (pedido do Sr. Cléo, 2026-12-15) -----
# Empresa -> usuários da aplicação e categorias; categoria -> menus;
# menu/funcionalidade -> subfuncionalidades; usuário -> perfis ->
# permissões -> funcionalidades. O token amarra usuário+empresa+perfis e
# expira de forma rolante em 7 dias: cada uso válido renova a validade;
# expirado/revogado, o acesso cai mesmo com SSO do Discord válido.


@dataclass(frozen=True)
class Company:
    """Empresa/cliente que contrata a Sophia (dona dos usuários/tokens)."""

    id: str
    name: str
    guild_ids: tuple[str, ...] = ()
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código da empresa")
        if not self.name.strip():
            raise ValueError("empresa precisa de nome.")
        for guild_id in self.guild_ids:
            _snowflake_text(guild_id, "guild_id")

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name,
                "guild_ids": list(self.guild_ids), "active": self.active,
                "created_at": self.created_at, "updated_at": self.updated_at}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Company:
        return cls(id=str(data["id"]), name=str(data["name"]),
                   guild_ids=tuple(str(g) for g in data.get("guild_ids") or ()),
                   active=bool(data.get("active", True)),
                   created_at=_iso(data.get("created_at")) or now_iso(),
                   updated_at=_iso(data.get("updated_at")) or now_iso())


@dataclass(frozen=True)
class Category:
    """Categoria que agrupa menus/funcionalidades (ex.: moderação)."""

    id: str
    name: str
    company_id: str | None = None
    description: str = ""
    sort_order: int = 0
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código da categoria")
        if self.company_id:
            _code(self.company_id, "empresa")
        if not self.name.strip():
            raise ValueError("categoria precisa de nome.")

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name,
                "company_id": self.company_id,
                "description": self.description,
                "sort_order": self.sort_order, "active": self.active,
                "created_at": self.created_at, "updated_at": self.updated_at}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Category:
        return cls(id=str(data["id"]), name=str(data["name"]),
                   company_id=_optional_text(data.get("company_id")),
                   description=str(data.get("description", "")),
                   sort_order=int(data.get("sort_order", 0)),
                   active=bool(data.get("active", True)),
                   created_at=_iso(data.get("created_at")) or now_iso(),
                   updated_at=_iso(data.get("updated_at")) or now_iso())


@dataclass(frozen=True)
class Menu:
    """Item de menu do painel, dentro de uma categoria."""

    id: str
    name: str
    category_id: str
    route: str = ""
    feature_id: str | None = None
    sort_order: int = 0
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código do menu")
        _code(self.category_id, "categoria")
        if self.feature_id:
            _code(self.feature_id, "funcionalidade")
        if not self.name.strip():
            raise ValueError("menu precisa de nome.")

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name,
                "category_id": self.category_id, "route": self.route,
                "feature_id": self.feature_id,
                "sort_order": self.sort_order, "active": self.active,
                "created_at": self.created_at, "updated_at": self.updated_at}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Menu:
        return cls(id=str(data["id"]), name=str(data["name"]),
                   category_id=str(data["category_id"]),
                   route=str(data.get("route", "")),
                   feature_id=_optional_text(data.get("feature_id")),
                   sort_order=int(data.get("sort_order", 0)),
                   active=bool(data.get("active", True)),
                   created_at=_iso(data.get("created_at")) or now_iso(),
                   updated_at=_iso(data.get("updated_at")) or now_iso())


@dataclass(frozen=True)
class SubFeature:
    """Subfuncionalidade: parte liberável de uma funcionalidade."""

    id: str
    name: str
    feature_id: str
    description: str = ""
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código da subfuncionalidade")
        _code(self.feature_id, "funcionalidade")
        if not self.name.strip():
            raise ValueError("subfuncionalidade precisa de nome.")

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name,
                "feature_id": self.feature_id,
                "description": self.description, "active": self.active,
                "created_at": self.created_at, "updated_at": self.updated_at}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SubFeature:
        return cls(id=str(data["id"]), name=str(data["name"]),
                   feature_id=str(data["feature_id"]),
                   description=str(data.get("description", "")),
                   active=bool(data.get("active", True)),
                   created_at=_iso(data.get("created_at")) or now_iso(),
                   updated_at=_iso(data.get("updated_at")) or now_iso())


@dataclass(frozen=True)
class ApplicationUser:
    """Usuário cliente da aplicação (SSO Discord), ligado a empresa/perfis.

    Diferente do usuário de administração do time (bot/admin_users.py):
    este é o cliente que só usa a Sophia enquanto tiver token válido.
    """

    id: str
    discord_user_id: str
    company_id: str
    profile_ids: tuple[str, ...] = ()
    name: str = ""
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código do usuário")
        _snowflake_text(self.discord_user_id, "discord_user_id")
        _code(self.company_id, "empresa")
        _codes(self.profile_ids, "perfil")

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "discord_user_id": self.discord_user_id,
                "company_id": self.company_id,
                "profile_ids": list(self.profile_ids), "name": self.name,
                "active": self.active, "created_at": self.created_at,
                "updated_at": self.updated_at}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ApplicationUser:
        return cls(id=str(data["id"]),
                   discord_user_id=str(data["discord_user_id"]),
                   company_id=str(data["company_id"]),
                   profile_ids=_codes(data.get("profile_ids"), "perfil"),
                   name=str(data.get("name", "")),
                   active=bool(data.get("active", True)),
                   created_at=_iso(data.get("created_at")) or now_iso(),
                   updated_at=_iso(data.get("updated_at")) or now_iso())


#: Validade rolante do token de acesso do cliente.
ACCESS_TOKEN_TTL_DAYS = 7


def hash_access_token(plaintext: str) -> str:
    """Hash do token (o texto puro nunca é persistido nem logado)."""
    return hashlib.sha256(plaintext.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AccessToken:
    """Token de acesso do cliente: usuário+empresa+perfis, expira em 7 dias.

    Só o hash fica gravado. Cada uso válido renova ``expires_at`` para
    agora+7 dias (rolante); expirado ou revogado, o acesso é negado.
    """

    id: str
    token_hash: str
    user_id: str
    company_id: str
    profile_ids: tuple[str, ...] = ()
    issued_at: str = field(default_factory=now_iso)
    expires_at: str = ""
    last_used_at: str | None = None
    revoked_at: str | None = None
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        if not self.id.strip() or not self.token_hash.strip():
            raise ValueError("token precisa de id e hash.")
        _code(self.user_id, "usuário")
        _code(self.company_id, "empresa")
        _codes(self.profile_ids, "perfil")
        if not self.expires_at:
            issued = datetime.fromisoformat(
                self.issued_at.replace("Z", "+00:00"))
            object.__setattr__(
                self, "expires_at",
                _iso(issued + timedelta(days=ACCESS_TOKEN_TTL_DAYS)))

    @property
    def active(self) -> bool:
        return self.revoked_at is None

    def is_valid_at(self, moment: datetime) -> bool:
        expires = datetime.fromisoformat(self.expires_at.replace("Z", "+00:00"))
        return self.revoked_at is None and moment < expires

    def public_dict(self) -> dict[str, Any]:
        """Visão segura para API/painel: nunca expõe o hash do token."""
        data = self.to_dict()
        data.pop("token_hash", None)
        data["active"] = self.active
        return data

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "token_hash": self.token_hash,
                "user_id": self.user_id, "company_id": self.company_id,
                "profile_ids": list(self.profile_ids),
                "issued_at": self.issued_at, "expires_at": self.expires_at,
                "last_used_at": self.last_used_at,
                "revoked_at": self.revoked_at,
                "created_at": self.created_at, "updated_at": self.updated_at}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AccessToken:
        return cls(id=str(data["id"]), token_hash=str(data["token_hash"]),
                   user_id=str(data["user_id"]),
                   company_id=str(data["company_id"]),
                   profile_ids=_codes(data.get("profile_ids"), "perfil"),
                   issued_at=_iso(data.get("issued_at")) or now_iso(),
                   expires_at=_iso(data.get("expires_at")) or "",
                   last_used_at=_iso(data.get("last_used_at")),
                   revoked_at=_iso(data.get("revoked_at")),
                   created_at=_iso(data.get("created_at")) or now_iso(),
                   updated_at=_iso(data.get("updated_at")) or now_iso())


class AccessTokenError(ValueError):
    """Token ausente, expirado, revogado ou de outro usuário/empresa."""


class AccessTokenService:
    """Emite, valida (rolando a validade) e revoga tokens de cliente.

    Referência de comportamento: Keycloak (token com expiração rolante),
    sem dependência externa nesta etapa — decisão em docs/data-model.md.
    O SSO do Discord identifica quem é; o token decide se ainda pode usar.
    """

    def __init__(self, tokens: Any, users: Any, companies: Any,
                 profiles: Any, permissions: Any, features: Any,
                 subfeatures: Any = None, menus: Any = None,
                 categories: Any = None) -> None:
        self._tokens, self._users, self._companies = tokens, users, companies
        self._profiles, self._permissions, self._features = (
            profiles, permissions, features)
        self._subfeatures, self._menus, self._categories = (
            subfeatures, menus, categories)

    def issue(self, *, user_id: str, now: datetime | None = None) -> tuple[AccessToken, str]:
        """Emite token para o usuário; texto puro só nesta resposta."""
        user = self._users.get(user_id)
        if user is None or not user.active:
            raise AccessTokenError("Usuário inexistente ou desativado.")
        company = self._companies.get(user.company_id)
        if company is None or not company.active:
            raise AccessTokenError("Empresa inexistente ou desativada.")
        moment = now or datetime.now(UTC)
        plaintext = "sophia_" + secrets.token_urlsafe(32)
        token = AccessToken(
            id=new_id("tok"), token_hash=hash_access_token(plaintext),
            user_id=user.id, company_id=user.company_id,
            profile_ids=tuple(user.profile_ids), issued_at=_iso(moment) or "",
            expires_at=_iso(moment + timedelta(days=ACCESS_TOKEN_TTL_DAYS)) or "")
        self._tokens.save(token)
        return token, plaintext

    def authenticate(self, plaintext: str, *, discord_user_id: str,
                     now: datetime | None = None) -> dict[str, Any]:
        """Valida SSO+token e rola a expiração para agora+7 dias.

        Negado (sem rolar) se expirado, revogado, de outro usuário do
        Discord, ou com usuário/empresa desativados: perdeu o acesso.
        """
        moment = now or datetime.now(UTC)
        digest = hash_access_token((plaintext or "").strip())
        token = next((t for t in self._tokens.list_all()
                      if hmac.compare_digest(t.token_hash, digest)), None)
        if token is None or not token.is_valid_at(moment):
            raise AccessTokenError(
                "Token inválido ou expirado. Peça um novo acesso.")
        user = self._users.get(token.user_id)
        company = self._companies.get(token.company_id)
        if (user is None or not user.active
                or user.discord_user_id != str(discord_user_id)
                or company is None or not company.active):
            raise AccessTokenError(
                "Token não pertence a este usuário ou o acesso foi desativado.")
        from dataclasses import replace as _replace
        rolled = _replace(
            token, last_used_at=_iso(moment),
            expires_at=_iso(moment + timedelta(days=ACCESS_TOKEN_TTL_DAYS)) or "",
            updated_at=_iso(moment) or "")
        self._tokens.save(rolled)
        return self._access_tree(rolled, user, company)

    def revoke(self, token_id: str, *, now: datetime | None = None) -> AccessToken:
        token = self._tokens.get(token_id)
        if token is None:
            raise AccessTokenError("Token não encontrado.")
        from dataclasses import replace as _replace
        revoked = _replace(token, revoked_at=_iso(now or datetime.now(UTC)),
                           updated_at=now_iso())
        self._tokens.save(revoked)
        return revoked

    def _access_tree(self, token: AccessToken, user: ApplicationUser,
                     company: Company) -> dict[str, Any]:
        """Árvore liberada: perfis->permissões->funcionalidades/sub/menus."""
        auth = AuthorizationService(self._profiles, self._permissions,
                                    self._features)
        feature_ids = auth.effective_feature_ids(user)
        # Perfis gravados no token limitam o que foi liberado na emissão.
        if token.profile_ids:
            scoped = ApplicationUser(
                id=user.id, discord_user_id=user.discord_user_id,
                company_id=user.company_id, profile_ids=token.profile_ids,
                name=user.name, active=user.active)
            feature_ids &= auth.effective_feature_ids(scoped)
        features = [self._features.get(f) for f in sorted(feature_ids)]
        features = [f for f in features if f is not None]
        subfeatures = []
        if self._subfeatures is not None:
            subfeatures = [s.to_dict() for s in self._subfeatures.list_all()
                           if s.active and s.feature_id in feature_ids]
        menus = []
        if self._menus is not None:
            menu_ids = {f.menu_id for f in features if f.menu_id}
            menus = [m.to_dict() for m in self._menus.list_all()
                     if m.active and (m.id in menu_ids
                                      or m.feature_id in feature_ids)]
        categories = []
        if self._categories is not None:
            category_ids = ({f.category_id for f in features if f.category_id}
                            | {m["category_id"] for m in menus})
            categories = [c.to_dict() for c in self._categories.list_all()
                          if c.active and c.id in category_ids]
        return {"token": token.public_dict(),
                "user": user.to_dict(), "company": company.to_dict(),
                "features": [f.to_dict() for f in features],
                "subfeatures": subfeatures, "menus": menus,
                "categories": categories}


# --- Catálogo RBAC padrão (seed idempotente) -----------------------------------
# Funcionalidades reais do painel/bot; permissões agrupam funcionalidades;
# perfis agrupam permissões. Semear não cria usuário nem senha.

FEATURE_CATALOG: tuple[Feature, ...] = (
    Feature("dashboard.view", "Ver dashboard de status"),
    Feature("monitoring.view", "Ver monitoramento"),
    Feature("events.view", "Ver registro de eventos/auditoria"),
    Feature("team.view", "Ver time de desenvolvimento"),
    Feature("team.manage", "Gerenciar time de desenvolvimento"),
    Feature("admin_users.manage", "Gerenciar usuários de administração"),
    Feature("guild_config.view", "Ver configuração do servidor"),
    Feature("guild_config.edit", "Editar configuração do servidor"),
    Feature("reaction_roles.view", "Ver cargos por reação"),
    Feature("reaction_roles.publish", "Publicar cargos por reação"),
    Feature("button_roles.edit", "Editar botões de cargo"),
    Feature("embeds.post", "Postar embed em canal"),
    Feature("embeds.schedule", "Agendar embed"),
    Feature("users.manage", "Gerenciar usuários, perfis, permissões e funcionalidades"),
)

PERMISSION_CATALOG: tuple[Permission, ...] = (
    Permission(
        "panel.view", "Visualizar painel",
        ("dashboard.view", "monitoring.view", "guild_config.view",
         "reaction_roles.view"),
    ),
    Permission(
        "panel.edit", "Editar painel",
        ("guild_config.edit", "reaction_roles.publish", "button_roles.edit",
         "embeds.post", "embeds.schedule"),
    ),
    Permission("team.view", "Visualizar time", ("team.view",)),
    Permission(
        "team.manage", "Gerenciar time e acessos",
        ("team.view", "team.manage", "admin_users.manage"),
    ),
    Permission("events.view", "Visualizar auditoria", ("events.view",)),
    Permission("users.manage", "Gerenciar usuários", ("users.manage",)),
)

PROFILE_CATALOG: tuple[Profile, ...] = (
    Profile(
        "admin", "Administrador",
        ("panel.view", "panel.edit", "team.manage", "events.view",
         "users.manage"),
        "Acesso total à área do time.",
    ),
    Profile(
        "operator", "Operador", ("panel.view", "events.view"),
        "Perfil já usado pela área de administração (bot/admin_users.py).",
    ),
    Profile(
        "auditor", "Auditor", ("events.view",),
        "Perfil já usado pela área de administração (bot/admin_users.py).",
    ),
    Profile(
        "developer", "Desenvolvedor",
        ("panel.view", "panel.edit", "events.view"),
    ),
    Profile(
        "project_manager", "Gerente de projetos",
        ("panel.view", "team.view", "events.view"),
    ),
    Profile("viewer", "Somente leitura", ("panel.view",)),
)


def seed_rbac(features: Any, permissions: Any, profiles: Any) -> dict[str, int]:
    """Semeia funcionalidades/permissões/perfis padrão (upsert por código).

    Idempotente e sem segredo: não cria usuário de administração.
    Retorna quantos documentos de cada tipo foram gravados.
    """
    for feature in FEATURE_CATALOG:
        features.save(feature)
    for permission in PERMISSION_CATALOG:
        permissions.save(permission)
    for profile in PROFILE_CATALOG:
        profiles.save(profile)
    return {
        "features": len(FEATURE_CATALOG),
        "permissions": len(PERMISSION_CATALOG),
        "profiles": len(PROFILE_CATALOG),
    }


# --- Serviços -------------------------------------------------------------------


class AuthorizationService:
    """RBAC: usuário → perfis → permissões → funcionalidades."""

    def __init__(self, profiles: Any, permissions: Any, features: Any) -> None:
        self._profiles = profiles
        self._permissions = permissions
        self._features = features

    def effective_feature_ids(self, user: Any) -> frozenset[str]:
        """Funcionalidades liberadas para o usuário (só itens ativos).

        Aceita o ``AdminUser`` de ``bot/admin_users.py`` (``profile``
        único + ``disabled``) e qualquer objeto com ``profile_ids``.
        """
        if getattr(user, "disabled", False) or not getattr(user, "active", True):
            return frozenset()
        profile_ids = getattr(user, "profile_ids", None)
        if not profile_ids:
            single = getattr(user, "profile", "")
            profile_ids = (single,) if single else ()
        feature_ids: set[str] = set()
        for profile_id in profile_ids:
            profile = self._profiles.get(profile_id)
            if profile is None or not profile.active:
                continue
            for permission_id in profile.permission_ids:
                permission = self._permissions.get(permission_id)
                if permission is None or not permission.active:
                    continue
                for feature_id in permission.feature_ids:
                    feature = self._features.get(feature_id)
                    if feature is not None and feature.active:
                        feature_ids.add(feature_id)
        return frozenset(feature_ids)

    def can(self, user: Any, feature_id: str) -> bool:
        """True se algum perfil do usuário libera a funcionalidade."""
        return _code(feature_id, "funcionalidade") in self.effective_feature_ids(user)


# --- Repositories (Ports & Adapters) --------------------------------------------
# Mesma interface mínima em todos os backends: get/save/delete/list_all.
# MongoDB é o destino principal (coleções de deploy/mongodb/init.js);
# JSON local é o fallback da VM e o relacional usa payload JSON por tabela.


class _EntityRepository:
    """Base comum: entidade, chave e ordenação da listagem."""

    entity: type = object
    collection_name: str = ""

    def _key(self, item: Any) -> str:
        return str(item.id)

    def _sorted(self, items: list[Any]) -> list[Any]:
        return sorted(items, key=lambda item: self._key(item))


class InMemoryRepository(_EntityRepository):
    """Repository em memória (testes/desenvolvimento)."""

    def __init__(self, items: Iterable[Any] = ()) -> None:
        self._items = {self._key(item): item for item in items}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            return self._items.get(str(key))

    def save(self, item: Any) -> None:
        with self._lock:
            self._items[self._key(item)] = item

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._items.pop(str(key), None) is not None

    def list_all(self) -> list[Any]:
        with self._lock:
            return self._sorted(list(self._items.values()))


class JsonFileRepository(_EntityRepository):
    """Repository em JSON local: uma seção por coleção num arquivo só.

    Formato: ``{"<coleção>": {"<id>": {...}, ...}, ...}`` — recarrega do
    disco a cada operação (bot e painel compartilham o arquivo).
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = threading.Lock()

    def _load_all(self) -> dict[str, Any]:
        if not self._path.exists():
            return {}
        raw = self._path.read_text(encoding="utf-8").strip()
        if not raw:
            return {}
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError(f"arquivo de cadastros inválido: {self._path}")
        return data

    def _load(self) -> dict[str, Any]:
        section = self._load_all().get(self.collection_name) or {}
        return {
            str(key): self.entity.from_dict(doc)  # type: ignore[attr-defined]
            for key, doc in section.items()
        }

    def _persist(self, items: dict[str, Any]) -> None:
        data = self._load_all()
        data[self.collection_name] = {
            key: items[key].to_dict() for key in sorted(items)
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        tmp.replace(self._path)

    def get(self, key: str) -> Any | None:
        with self._lock:
            return self._load().get(str(key))

    def save(self, item: Any) -> None:
        with self._lock:
            items = self._load()
            items[self._key(item)] = item
            self._persist(items)

    def delete(self, key: str) -> bool:
        with self._lock:
            items = self._load()
            removed = items.pop(str(key), None) is not None
            if removed:
                self._persist(items)
            return removed

    def list_all(self) -> list[Any]:
        with self._lock:
            return self._sorted(list(self._load().values()))


def _mongo_doc(item: Any) -> dict[str, Any]:
    """Documento Mongo: ``_id`` = chave e datas como ``datetime`` (TTL)."""
    doc = item.to_dict()
    for name in DATE_FIELDS:
        value = doc.get(name)
        if isinstance(value, str) and value:
            doc[name] = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return doc


class MongoRepository(_EntityRepository):
    """Repository MongoDB (coleção injetável; pymongo em produção)."""

    def __init__(self, collection: Any) -> None:
        self._collection = collection
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            doc = self._collection.find_one({"_id": str(key)})
        return self.entity.from_dict(doc) if doc else None  # type: ignore[attr-defined]

    def save(self, item: Any) -> None:
        key = self._key(item)
        with self._lock:
            self._collection.replace_one(
                {"_id": key}, {"_id": key, **_mongo_doc(item)}, upsert=True
            )

    def delete(self, key: str) -> bool:
        with self._lock:
            result = self._collection.delete_one({"_id": str(key)})
        return bool(getattr(result, "deleted_count", 0))

    def list_all(self) -> list[Any]:
        with self._lock:
            docs = list(self._collection.find({}))
        return self._sorted(
            [self.entity.from_dict(doc) for doc in docs]  # type: ignore[attr-defined]
        )


class SqlRepository(_EntityRepository):
    """Repository relacional: tabela por coleção, payload JSON do agregado."""

    def __init__(self, store: Any) -> None:
        self._store = store

    def _guild_id(self, item: Any) -> int | None:
        guild_id = getattr(item, "guild_id", None)
        return int(guild_id) if guild_id else None

    def get(self, key: str) -> Any | None:
        doc = self._store.get(self.collection_name, str(key))
        return self.entity.from_dict(doc) if doc else None  # type: ignore[attr-defined]

    def save(self, item: Any) -> None:
        self._store.save(
            self.collection_name, self._key(item), self._guild_id(item),
            item.to_dict(),
        )

    def delete(self, key: str) -> bool:
        return self._store.delete(self.collection_name, str(key))

    def list_all(self) -> list[Any]:
        return self._sorted(
            [
                self.entity.from_dict(doc)  # type: ignore[attr-defined]
                for doc in self._store.list_all(self.collection_name)
            ]
        )


def _concrete(base: type, entity: type, collection: str, name: str) -> type:
    """Classe concreta de repository para uma entidade/coleção."""
    return type(name, (base,), {"entity": entity, "collection_name": collection})


_ENTITIES = (
    ("TeamMember", TeamMember, "team_members"),
    ("Profile", Profile, "profiles"),
    ("Permission", Permission, "permissions"),
    ("Feature", Feature, "features"),
    ("DiscordUser", DiscordUserRecord, "users"),
    ("PanelSession", PanelSessionRecord, "panel_sessions"),
    ("EmbedTemplate", EmbedTemplate, "embed_templates"),
    ("ScheduledMessage", ScheduledMessage, "scheduled_messages"),
    ("Company", Company, "companies"),
    ("Category", Category, "categories"),
    ("Menu", Menu, "menus"),
    ("SubFeature", SubFeature, "subfeatures"),
    ("ApplicationUser", ApplicationUser, "application_users"),
    ("AccessToken", AccessToken, "access_tokens"),
)

for _label, _entity, _collection in _ENTITIES:
    globals()[f"InMemory{_label}Repository"] = _concrete(
        InMemoryRepository, _entity, _collection, f"InMemory{_label}Repository"
    )
    globals()[f"Json{_label}Repository"] = _concrete(
        JsonFileRepository, _entity, _collection, f"Json{_label}Repository"
    )
    globals()[f"Mongo{_label}Repository"] = _concrete(
        MongoRepository, _entity, _collection, f"Mongo{_label}Repository"
    )
    globals()[f"Sql{_label}Repository"] = _concrete(
        SqlRepository, _entity, _collection, f"Sql{_label}Repository"
    )


def _find_by(repository: Any, attr: str, value: Any) -> Any | None:
    for item in repository.list_all():
        if getattr(item, attr, None) == value:
            return item
    return None


def team_member_by_discord(repository: Any, discord_user_id: str) -> TeamMember | None:
    """Membro do time ligado a um usuário Discord (ou None)."""
    return _find_by(repository, "discord_user_id", str(discord_user_id))
