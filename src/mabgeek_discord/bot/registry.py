"""Cadastros e controle de acesso (RBAC) da Sophia — entidades e repositories.

Modelo (docs/data-model.md): **Usuário** de administração (login
usuário/senha, senha só como hash PBKDF2) tem **perfis**; **perfil** tem
**permissões**; **permissão** libera **funcionalidades**. O usuário de
administração pode estar ligado a um **membro do time de desenvolvimento**
(cadastro organizacional: nome, papel/função, contatos de trabalho e IDs
Discord/GitHub/Slack/Trello). Também ficam aqui as entidades propostas no
MER: usuário Discord do painel, sessão, evento/auditoria, template e
agendamento de embed.

Camadas (Ports & Adapters): entidades puras + repositories em memória,
JSON local (fallback), MongoDB e relacional — a fábrica em
``bot/storage.py`` escolhe o backend só por variáveis de ambiente.
Nenhum segredo aqui: senha só como hash, token só criptografado/hash.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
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
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _code(self.id, "código da funcionalidade")
        if not self.name.strip():
            raise ValueError("funcionalidade precisa de nome.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "description": self.description,
            "active": self.active, "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Feature:
        return cls(
            id=str(data["id"]), name=str(data["name"]),
            description=str(data.get("description", "")),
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


# --- Senha de administração (hash PBKDF2, stdlib) ------------------------------

_PBKDF2_ITERATIONS = 600_000
MIN_PASSWORD_LENGTH = 12


def hash_password(password: str, *, iterations: int = _PBKDF2_ITERATIONS) -> str:
    """Hash de senha ``pbkdf2_sha256$iterações$salt$hash`` (base64).

    A senha em texto puro nunca é guardada nem logada.
    """
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"senha de administração deve ter pelo menos {MIN_PASSWORD_LENGTH} caracteres."
        )
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, iterations
    )
    return "pbkdf2_sha256${}${}${}".format(
        iterations,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, password_hash: str) -> bool:
    """Confere a senha contra o hash guardado (tempo constante)."""
    try:
        scheme, iterations, salt_b64, digest_b64 = password_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest, expected)


@dataclass(frozen=True)
class AdminUser:
    """Usuário de administração (login usuário/senha da área do time).

    Tem **perfis** (RBAC) e pode estar ligado a um membro do time.
    ``password_hash`` é só o hash PBKDF2; nunca exponha em API/log
    (use :meth:`public_dict`).
    """

    id: str
    username: str
    password_hash: str
    profile_ids: tuple[str, ...] = ()
    team_member_id: str | None = None
    active: bool = True
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)
    last_login_at: str | None = None

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise ValueError("usuário de administração precisa de id.")
        if not _USERNAME_RE.match(self.username):
            raise ValueError(
                f"username inválido: {self.username!r} "
                "(3–64, minúsculas/dígitos/._-)"
            )
        if not self.password_hash.startswith("pbkdf2_sha256$"):
            raise ValueError("password_hash deve ser hash PBKDF2 (nunca senha pura).")
        _codes(self.profile_ids, "perfil")

    def public_dict(self) -> dict[str, Any]:
        """Visão segura para API/log: sem o hash da senha."""
        data = self.to_dict()
        data.pop("password_hash", None)
        return data

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "username": self.username,
            "password_hash": self.password_hash,
            "profile_ids": list(self.profile_ids),
            "team_member_id": self.team_member_id, "active": self.active,
            "created_at": self.created_at, "updated_at": self.updated_at,
            "last_login_at": self.last_login_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AdminUser:
        return cls(
            id=str(data["id"]),
            username=str(data["username"]).strip().lower(),
            password_hash=str(data["password_hash"]),
            profile_ids=_codes(data.get("profile_ids"), "perfil"),
            team_member_id=_optional_text(data.get("team_member_id")),
            active=bool(data.get("active", True)),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
            last_login_at=_iso(data.get("last_login_at")),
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
class AuditEvent:
    """Registro de evento/auditoria (append-only): quem fez o quê, quando."""

    id: str
    type: str
    created_at: str = field(default_factory=now_iso)
    actor_user_id: str | None = None
    team_member_id: str | None = None
    guild_id: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id.strip() or not _EVENT_TYPE_RE.match(self.type):
            raise ValueError(f"evento inválido: id={self.id!r} type={self.type!r}")
        _snowflake_text(self.actor_user_id, "actor_user_id", required=False)
        _snowflake_text(self.guild_id, "guild_id", required=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "type": self.type, "created_at": self.created_at,
            "actor_user_id": self.actor_user_id,
            "team_member_id": self.team_member_id, "guild_id": self.guild_id,
            "details": dict(self.details),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AuditEvent:
        return cls(
            id=str(data["id"]), type=str(data["type"]),
            created_at=_iso(data.get("created_at")) or now_iso(),
            actor_user_id=_optional_text(data.get("actor_user_id")),
            team_member_id=_optional_text(data.get("team_member_id")),
            guild_id=_optional_text(data.get("guild_id")),
            details=dict(data.get("details") or {}),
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


# --- Catálogo RBAC padrão (seed idempotente) -----------------------------------
# Funcionalidades reais do painel/bot; permissões agrupam funcionalidades;
# perfis agrupam permissões. Semear não cria usuário nem senha.

FEATURE_CATALOG: tuple[Feature, ...] = (
    Feature("dashboard.view", "Ver dashboard de status"),
    Feature("monitoring.view", "Ver monitoramento"),
    Feature("audit.view", "Ver registro de eventos/auditoria"),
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
    Permission("audit.view", "Visualizar auditoria", ("audit.view",)),
)

PROFILE_CATALOG: tuple[Profile, ...] = (
    Profile(
        "admin", "Administrador",
        ("panel.view", "panel.edit", "team.manage", "audit.view"),
        "Acesso total à área do time.",
    ),
    Profile(
        "developer", "Desenvolvedor",
        ("panel.view", "panel.edit", "audit.view"),
    ),
    Profile(
        "project_manager", "Gerente de projetos",
        ("panel.view", "team.view", "audit.view"),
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


class AdminAuthService:
    """Cadastro/autenticação de usuários de administração (usuário/senha)."""

    def __init__(self, admin_users: Any) -> None:
        self._users = admin_users

    def create_admin(
        self,
        username: str,
        password: str,
        *,
        profile_ids: Iterable[str] = ("admin",),
        team_member_id: str | None = None,
    ) -> AdminUser:
        """Cria usuário com senha em hash. Username é único (minúsculas)."""
        normalized = str(username or "").strip().lower()
        if self._users.get_by_username(normalized) is not None:
            raise ValueError(f"username já existe: {normalized!r}")
        user = AdminUser(
            id=new_id("adm"),
            username=normalized,
            password_hash=hash_password(password),
            profile_ids=_codes(profile_ids, "perfil"),
            team_member_id=team_member_id,
        )
        self._users.save(user)
        return user

    def authenticate(self, username: str, password: str) -> AdminUser | None:
        """Confere usuário/senha; None se inválido ou usuário inativo."""
        user = self._users.get_by_username(str(username or "").strip().lower())
        if user is None or not user.active:
            return None
        if not verify_password(password, user.password_hash):
            return None
        updated = replace(user, last_login_at=now_iso(), updated_at=now_iso())
        self._users.save(updated)
        return updated

    def change_password(self, user_id: str, new_password: str) -> AdminUser:
        user = self._users.get(user_id)
        if user is None:
            raise ValueError(f"usuário de administração não encontrado: {user_id!r}")
        updated = replace(
            user, password_hash=hash_password(new_password), updated_at=now_iso()
        )
        self._users.save(updated)
        return updated


class AuthorizationService:
    """RBAC: usuário → perfis → permissões → funcionalidades."""

    def __init__(self, profiles: Any, permissions: Any, features: Any) -> None:
        self._profiles = profiles
        self._permissions = permissions
        self._features = features

    def effective_feature_ids(self, user: AdminUser) -> frozenset[str]:
        """Funcionalidades liberadas para o usuário (só itens ativos)."""
        if not user.active:
            return frozenset()
        feature_ids: set[str] = set()
        for profile_id in user.profile_ids:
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

    def can(self, user: AdminUser, feature_id: str) -> bool:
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
    ("AdminUser", AdminUser, "admin_users"),
    ("Profile", Profile, "profiles"),
    ("Permission", Permission, "permissions"),
    ("Feature", Feature, "features"),
    ("DiscordUser", DiscordUserRecord, "users"),
    ("PanelSession", PanelSessionRecord, "panel_sessions"),
    ("AuditEvent", AuditEvent, "audit_events"),
    ("EmbedTemplate", EmbedTemplate, "embed_templates"),
    ("ScheduledMessage", ScheduledMessage, "scheduled_messages"),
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


# Busca por username nos repositories de AdminUser (interface do serviço).
def _admin_get_by_username(self: Any, username: str) -> AdminUser | None:
    return _find_by(self, "username", str(username).strip().lower())


for _cls_name in (
    "InMemoryAdminUserRepository", "JsonAdminUserRepository",
    "MongoAdminUserRepository", "SqlAdminUserRepository",
):
    globals()[_cls_name].get_by_username = _admin_get_by_username
