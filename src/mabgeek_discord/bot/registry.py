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

import json
import re
import threading
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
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
        "last_seen_at", "access_token_expires_at",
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
class UserPanelStateRecord:
    """Estado/preferências do painel por usuário, separado da sessão.

    Servidor/módulo selecionados, breadcrumb e tema/idioma ficam aqui para
    serem restaurados ao voltar — inclusive depois de a sessão/token
    expirar ou de logout. Apagar/expirar sessão nunca apaga este registro.
    """

    user_id: str
    selected_guild_id: str | None = None
    favorite_guild_ids: tuple[str, ...] = ()
    current_module_id: str | None = None
    theme: str = "system"  # system | light | dark
    locale: str = "pt-BR"
    breadcrumb: tuple[dict[str, Any], ...] = ()
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _snowflake_text(self.user_id, "user_id")
        _snowflake_text(self.selected_guild_id, "selected_guild_id", required=False)
        if len(self.favorite_guild_ids) > 100:
            raise ValueError("favorite_guild_ids aceita no máximo 100 servidores.")
        seen: set[str] = set()
        for guild_id in self.favorite_guild_ids:
            _snowflake_text(guild_id, "favorite_guild_ids")
            if guild_id in seen:
                raise ValueError("favorite_guild_ids não aceita duplicados.")
            seen.add(guild_id)
        if self.current_module_id:
            _code(self.current_module_id, "módulo atual")
        if self.theme not in ("system", "light", "dark"):
            raise ValueError(f"theme inválido: {self.theme!r} (system/light/dark)")
        if not re.fullmatch(r"[a-z]{2,3}-[A-Z]{2}", self.locale or ""):
            raise ValueError(f"locale inválido: {self.locale!r} (ex.: pt-BR)")

    @property
    def id(self) -> str:
        return self.user_id

    @property
    def guild_id(self) -> str | None:  # índice relacional opcional
        return self.selected_guild_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "user_id": self.user_id,
            "selected_guild_id": self.selected_guild_id,
            "favorite_guild_ids": list(self.favorite_guild_ids),
            "current_module_id": self.current_module_id,
            "theme": self.theme,
            "locale": self.locale,
            "breadcrumb": [dict(item) for item in self.breadcrumb],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserPanelStateRecord:
        return cls(
            user_id=str(data["user_id"]),
            selected_guild_id=_optional_text(data.get("selected_guild_id")),
            favorite_guild_ids=tuple(dict.fromkeys(
                str(item) for item in data.get("favorite_guild_ids") or ()
                if isinstance(item, (str, int)) and str(item).isdigit()
            ))[:100],
            current_module_id=_optional_text(data.get("current_module_id")),
            theme=str(data.get("theme", "system")),
            locale=str(data.get("locale", "pt-BR")),
            breadcrumb=tuple(
                dict(item) for item in data.get("breadcrumb") or ()
                if isinstance(item, dict)
            ),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


@dataclass(frozen=True)
class PanelSessionRecord:
    """Sessão persistida do painel (SSO Discord, validade rolante).

    Guarda só o **hash** do session_id/CSRF e os tokens OAuth do Discord
    **criptografados** no app — nunca texto puro. O perfil público mínimo
    fica junto para reconstruir a sessão após reiniciar o painel sem
    depender do conteúdo do cookie. Expirar/apagar esta sessão não apaga
    configurações de servidores nem cadastros do usuário.
    """

    session_id_hash: str
    user_id: str
    issued_at: str
    expires_at: str
    csrf_token_hash: str = ""
    access_token_ciphertext: str | None = None
    username: str = ""
    global_name: str | None = None
    avatar: str | None = None
    discriminator: str | None = None
    last_seen_at: str | None = None
    access_token_expires_at: str | None = None
    refresh_token_ciphertext: str | None = None
    scopes: tuple[str, ...] = ()
    device_label: str = ""
    user_agent: str = ""
    ip_hash: str = ""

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
            "username": self.username,
            "global_name": self.global_name,
            "avatar": self.avatar,
            "discriminator": self.discriminator,
            "last_seen_at": self.last_seen_at,
            "access_token_expires_at": self.access_token_expires_at,
            "refresh_token_ciphertext": self.refresh_token_ciphertext,
            "scopes": list(self.scopes),
            "device_label": self.device_label,
            "user_agent": self.user_agent,
            "ip_hash": self.ip_hash,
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
            username=str(data.get("username", "")),
            global_name=_optional_text(data.get("global_name")),
            avatar=_optional_text(data.get("avatar")),
            discriminator=_optional_text(data.get("discriminator")),
            last_seen_at=_iso(data.get("last_seen_at")),
            access_token_expires_at=_iso(data.get("access_token_expires_at")),
            refresh_token_ciphertext=_optional_text(
                data.get("refresh_token_ciphertext")
            ),
            scopes=tuple(str(scope) for scope in data.get("scopes") or ()),
            device_label=str(data.get("device_label", "")),
            user_agent=str(data.get("user_agent", "")),
            ip_hash=str(data.get("ip_hash", "")),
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
    ("PanelState", UserPanelStateRecord, "panel_states"),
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
