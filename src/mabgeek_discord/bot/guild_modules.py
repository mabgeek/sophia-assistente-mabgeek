"""Módulos vendáveis por servidor: Moderação, Suporte, Conteúdo e Voz.

Entidades e regras puras (sem HTTP/Discord) dos quatro módulos do painel
que faltavam no back-end. Tudo é por ``guild_id`` e persistido pelo mesmo
padrão dos demais cadastros (``bot/registry.py``: JSON local, MongoDB ou
relacional, escolhido em ``bot/storage.py``):

- :class:`GuildModuleConfig` — configuração de um módulo num servidor
  (ligado/desligado + ``settings`` validadas por módulo, abaixo).
- :class:`SupportTicket` — chamado da fila de suporte do servidor.
- :class:`Announcement` — anúncio/conteúdo em rascunho, agendado,
  aprovado ou publicado (publicação real pelo bot, no painel).
- :class:`ModerationCase` — registro de ação de moderação (manual ou
  automod), para histórico/auditoria do servidor.

Escopo enxuto de MVP: nada de marca/textos de terceiros, sem selfbot,
streaming ou apostas. Voz, nesta etapa, é **configuração persistida**
(canal de espera, nome/limite/bitrate padrão dos canais temporários);
a criação automática de canais pelo bot é a etapa seguinte e o contrato
diz isso explicitamente, sem fingir que já acontece.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from .registry import (
    InMemoryRepository,
    JsonFileRepository,
    MongoRepository,
    SqlRepository,
    _iso,
    _optional_text,
    _snowflake_text,
    new_id,
    now_iso,
)

#: Módulos com back-end real nesta entrega (ids do contrato do front).
GUILD_MODULE_IDS = ("moderacao", "suporte", "conteudo", "voz")

TICKET_STATUSES = ("open", "in_progress", "resolved", "closed")
TICKET_PRIORITIES = ("low", "normal", "high")
ANNOUNCEMENT_STATUSES = ("draft", "scheduled", "approved", "published", "cancelled")
MODERATION_ACTIONS = ("warn", "note", "timeout", "kick", "ban", "automod_block")

_INVITE_RE = re.compile(
    r"(discord\.gg/|discord(?:app)?\.com/invite/)", re.IGNORECASE
)
_LINK_RE = re.compile(r"https?://", re.IGNORECASE)
_MENTION_RE = re.compile(r"<@[!&]?\d+>")


class ModuleValidationError(ValueError):
    """Configuração/entrada de módulo inválida (mensagem em pt-BR)."""


# --- Configuração por módulo ---------------------------------------------------
# Schema declarativo: campo -> (tipo, padrão). Tipos: bool, snowflake|null,
# texto com limite, inteiro em faixa, lista de textos, enum. A validação é
# estrita: campo desconhecido ou tipo errado é erro, nunca é ignorado.

_SETTINGS_SCHEMA: dict[str, dict[str, tuple[str, Any]]] = {
    "moderacao": {
        "log_channel_id": ("snowflake", None),
        "automod_enabled": ("bool", False),
        "blocked_words": ("word_list", ()),
        "block_invite_links": ("bool", False),
        "block_links": ("bool", False),
        "max_mentions": ("int:0:20", 0),  # 0 = sem limite
        "automod_action": ("enum:delete,warn", "delete"),
        "warn_message": ("text:300", ""),
    },
    "suporte": {
        "support_channel_id": ("snowflake", None),
        "staff_role_id": ("snowflake", None),
        "welcome_message": ("text:500", ""),
        "categories": ("category_list", ("geral",)),
    },
    "conteudo": {
        "default_channel_id": ("snowflake", None),
        "require_approval": ("bool", False),
    },
    "voz": {
        "lobby_channel_id": ("snowflake", None),
        "naming_template": ("text:80", "Sala de {user}"),
        "default_user_limit": ("int:0:99", 0),  # 0 = sem limite (Discord)
        "default_bitrate_kbps": ("int:8:384", 64),
        "auto_delete_empty": ("bool", True),
    },
}


def default_settings(module_id: str) -> dict[str, Any]:
    """Configurações padrão seguras do módulo (nada ligado sem o admin)."""
    schema = _SETTINGS_SCHEMA.get(module_id)
    if schema is None:
        raise ModuleValidationError(f"Módulo desconhecido: {module_id}.")
    return {
        name: list(default) if isinstance(default, tuple) else default
        for name, (_kind, default) in schema.items()
    }


def _validate_value(module_id: str, name: str, kind: str, value: Any) -> Any:
    label = f"{module_id}.{name}"
    if kind == "bool":
        if not isinstance(value, bool):
            raise ModuleValidationError(f"{label} deve ser true ou false.")
        return value
    if kind == "snowflake":
        if value in (None, ""):
            return None
        text = str(value).strip()
        if isinstance(value, bool) or not text.isdigit() or int(text) <= 0:
            raise ModuleValidationError(
                f"{label} deve ser o ID numérico do Discord ou null."
            )
        return text
    if kind.startswith("text:"):
        limit = int(kind.split(":", 1)[1])
        if not isinstance(value, str) or len(value) > limit:
            raise ModuleValidationError(
                f"{label} deve ser texto de até {limit} caracteres."
            )
        return value.strip()
    if kind.startswith("int:"):
        _tag, low, high = kind.split(":")
        if isinstance(value, bool) or not isinstance(value, int):
            raise ModuleValidationError(f"{label} deve ser um número inteiro.")
        if not int(low) <= value <= int(high):
            raise ModuleValidationError(
                f"{label} deve ficar entre {low} e {high}."
            )
        return value
    if kind.startswith("enum:"):
        options = kind.split(":", 1)[1].split(",")
        if value not in options:
            raise ModuleValidationError(
                f"{label} deve ser um de: {', '.join(options)}."
            )
        return value
    if kind in ("word_list", "category_list"):
        limit, item_limit = (50, 40) if kind == "word_list" else (10, 40)
        if not isinstance(value, list) or len(value) > limit:
            raise ModuleValidationError(
                f"{label} deve ser lista de até {limit} textos."
            )
        items: list[str] = []
        for item in value:
            if not isinstance(item, str) or not item.strip() \
                    or len(item.strip()) > item_limit:
                raise ModuleValidationError(
                    f"{label}: cada item deve ser texto de 1 a "
                    f"{item_limit} caracteres."
                )
            cleaned = item.strip().lower() if kind == "word_list" else item.strip()
            if cleaned not in items:
                items.append(cleaned)
        if kind == "category_list" and not items:
            raise ModuleValidationError(f"{label} precisa de ao menos uma categoria.")
        return items
    raise AssertionError(kind)  # pragma: no cover - schema interno


def validate_settings(
    module_id: str, payload: Any, *, current: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Mescla ``payload`` (parcial) sobre o atual/padrão, validando tudo."""
    schema = _SETTINGS_SCHEMA.get(module_id)
    if schema is None:
        raise ModuleValidationError(f"Módulo desconhecido: {module_id}.")
    if not isinstance(payload, dict):
        raise ModuleValidationError("settings deve ser um objeto JSON.")
    unknown = sorted(set(payload) - set(schema))
    if unknown:
        raise ModuleValidationError(
            f"Campos de configuração desconhecidos em {module_id}: "
            + ", ".join(unknown)
        )
    merged = dict(current) if current is not None else default_settings(module_id)
    for name, value in payload.items():
        merged[name] = _validate_value(module_id, name, schema[name][0], value)
    if module_id == "voz":
        template = str(merged.get("naming_template") or "")
        if "{user}" not in template:
            raise ModuleValidationError(
                "voz.naming_template deve conter {user} (nome de quem criou a sala)."
            )
    return merged


@dataclass(frozen=True)
class GuildModuleConfig:
    """Configuração de um módulo num servidor (chave ``guild_id:modulo``)."""

    guild_id: str
    module_id: str
    enabled: bool = False
    settings: dict[str, Any] = field(default_factory=dict)
    updated_by: str = ""
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _snowflake_text(self.guild_id, "guild_id")
        if self.module_id not in GUILD_MODULE_IDS:
            raise ValueError(f"módulo inválido: {self.module_id!r}")
        # Normaliza/valida sempre: o que está gravado é o que o bot lê.
        object.__setattr__(
            self, "settings", validate_settings(self.module_id, dict(self.settings))
        )

    @property
    def id(self) -> str:
        return f"{self.guild_id}:{self.module_id}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "guild_id": self.guild_id, "module_id": self.module_id,
            "enabled": self.enabled, "settings": dict(self.settings),
            "updated_by": self.updated_by,
            "created_at": self.created_at, "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GuildModuleConfig:
        return cls(
            guild_id=str(data["guild_id"]), module_id=str(data["module_id"]),
            enabled=bool(data.get("enabled", False)),
            settings=dict(data.get("settings") or {}),
            updated_by=str(data.get("updated_by", "")),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


def default_module_config(guild_id: int | str, module_id: str) -> GuildModuleConfig:
    """Config padrão (desligada) ainda não gravada — leitura honesta."""
    return GuildModuleConfig(
        guild_id=str(guild_id), module_id=module_id, enabled=False,
        settings=default_settings(module_id),
    )


# --- Suporte -------------------------------------------------------------------


@dataclass(frozen=True)
class SupportTicket:
    """Chamado da fila de suporte de um servidor."""

    id: str
    guild_id: str
    subject: str
    description: str = ""
    category: str = "geral"
    priority: str = "normal"
    status: str = "open"
    requester_user_id: str = ""
    requester_name: str = ""
    assigned_to_user_id: str | None = None
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _snowflake_text(self.guild_id, "guild_id")
        if not self.subject.strip() or len(self.subject) > 120:
            raise ValueError("subject deve ter de 1 a 120 caracteres.")
        if len(self.description) > 2000:
            raise ValueError("description deve ter até 2000 caracteres.")
        if self.status not in TICKET_STATUSES:
            raise ValueError(f"status inválido: {self.status!r}")
        if self.priority not in TICKET_PRIORITIES:
            raise ValueError(f"priority inválida: {self.priority!r}")
        _snowflake_text(self.assigned_to_user_id, "assigned_to_user_id",
                        required=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "guild_id": self.guild_id,
            "subject": self.subject, "description": self.description,
            "category": self.category, "priority": self.priority,
            "status": self.status,
            "requester_user_id": self.requester_user_id,
            "requester_name": self.requester_name,
            "assigned_to_user_id": self.assigned_to_user_id,
            "created_at": self.created_at, "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SupportTicket:
        return cls(
            id=str(data["id"]), guild_id=str(data["guild_id"]),
            subject=str(data["subject"]),
            description=str(data.get("description", "")),
            category=str(data.get("category", "geral")),
            priority=str(data.get("priority", "normal")),
            status=str(data.get("status", "open")),
            requester_user_id=str(data.get("requester_user_id", "")),
            requester_name=str(data.get("requester_name", "")),
            assigned_to_user_id=_optional_text(data.get("assigned_to_user_id")),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
        )


# --- Conteúdo ------------------------------------------------------------------


@dataclass(frozen=True)
class Announcement:
    """Anúncio do servidor: rascunho → agendado/aprovado → publicado."""

    id: str
    guild_id: str
    title: str
    body: str = ""
    channel_id: str | None = None
    status: str = "draft"
    scheduled_for: str | None = None
    message_id: str | None = None
    created_by: str = ""
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)
    published_at: str | None = None

    def __post_init__(self) -> None:
        _snowflake_text(self.guild_id, "guild_id")
        if not self.title.strip() or len(self.title) > 200:
            raise ValueError("title deve ter de 1 a 200 caracteres.")
        if len(self.body) > 4000:
            raise ValueError("body deve ter até 4000 caracteres.")
        if self.status not in ANNOUNCEMENT_STATUSES:
            raise ValueError(f"status inválido: {self.status!r}")
        _snowflake_text(self.channel_id, "channel_id", required=False)
        _snowflake_text(self.message_id, "message_id", required=False)

    def embed_dict(self) -> dict[str, Any]:
        """Embed única do anúncio (título + corpo), sem marca de terceiros."""
        embed: dict[str, Any] = {"title": self.title.strip()}
        if self.body.strip():
            embed["description"] = self.body.strip()
        return embed

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "guild_id": self.guild_id, "title": self.title,
            "body": self.body, "channel_id": self.channel_id,
            "status": self.status, "scheduled_for": self.scheduled_for,
            "message_id": self.message_id, "created_by": self.created_by,
            "created_at": self.created_at, "updated_at": self.updated_at,
            "published_at": self.published_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Announcement:
        return cls(
            id=str(data["id"]), guild_id=str(data["guild_id"]),
            title=str(data["title"]), body=str(data.get("body", "")),
            channel_id=_optional_text(data.get("channel_id")),
            status=str(data.get("status", "draft")),
            scheduled_for=_iso(data.get("scheduled_for")),
            message_id=_optional_text(data.get("message_id")),
            created_by=str(data.get("created_by", "")),
            created_at=_iso(data.get("created_at")) or now_iso(),
            updated_at=_iso(data.get("updated_at")) or now_iso(),
            published_at=_iso(data.get("published_at")),
        )


# --- Moderação -----------------------------------------------------------------


@dataclass(frozen=True)
class ModerationCase:
    """Ação de moderação registrada (manual do painel ou automod do bot)."""

    id: str
    guild_id: str
    action: str
    target_user_id: str | None = None
    target_name: str = ""
    reason: str = ""
    actor_user_id: str = ""
    actor_name: str = ""
    duration_minutes: int | None = None
    created_at: str = field(default_factory=now_iso)

    def __post_init__(self) -> None:
        _snowflake_text(self.guild_id, "guild_id")
        if self.action not in MODERATION_ACTIONS:
            raise ValueError(f"action inválida: {self.action!r}")
        if len(self.reason) > 500:
            raise ValueError("reason deve ter até 500 caracteres.")
        _snowflake_text(self.target_user_id, "target_user_id", required=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "guild_id": self.guild_id, "action": self.action,
            "target_user_id": self.target_user_id,
            "target_name": self.target_name, "reason": self.reason,
            "actor_user_id": self.actor_user_id, "actor_name": self.actor_name,
            "duration_minutes": self.duration_minutes,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ModerationCase:
        duration = data.get("duration_minutes")
        return cls(
            id=str(data["id"]), guild_id=str(data["guild_id"]),
            action=str(data["action"]),
            target_user_id=_optional_text(data.get("target_user_id")),
            target_name=str(data.get("target_name", "")),
            reason=str(data.get("reason", "")),
            actor_user_id=str(data.get("actor_user_id", "")),
            actor_name=str(data.get("actor_name", "")),
            duration_minutes=int(duration) if duration else None,
            created_at=_iso(data.get("created_at")) or now_iso(),
        )


def new_ticket_id() -> str:
    return new_id("ticket")


def new_announcement_id() -> str:
    return new_id("anuncio")


def new_case_id() -> str:
    return new_id("caso")


# --- Automod básico ------------------------------------------------------------


@dataclass(frozen=True)
class AutomodDecision:
    """Mensagem barrada pelo automod: regra, ação configurada e motivo."""

    rule: str  # blocked_word | invite_link | link | mention_spam
    action: str  # delete | warn
    reason: str
    warn_message: str = ""  # texto extra configurado pelo servidor


def evaluate_automod(
    config: GuildModuleConfig | None, content: str
) -> AutomodDecision | None:
    """Avalia uma mensagem contra a config de moderação do servidor.

    Só age com módulo ligado **e** ``automod_enabled``; padrão é silêncio
    (``None``). Palavra bloqueada casa como palavra inteira (sem acento
    tratado — comparação simples em minúsculas, documentada).
    """
    if config is None or not config.enabled:
        return None
    settings = config.settings
    if not settings.get("automod_enabled"):
        return None
    text = content or ""
    lowered = text.lower()
    action = str(settings.get("automod_action") or "delete")
    warn_message = str(settings.get("warn_message") or "")
    for word in settings.get("blocked_words") or ():
        if re.search(rf"(?<!\w){re.escape(str(word))}(?!\w)", lowered):
            return AutomodDecision(
                "blocked_word", action,
                "Mensagem com palavra bloqueada pela moderação do servidor.",
                warn_message,
            )
    if settings.get("block_invite_links") and _INVITE_RE.search(text):
        return AutomodDecision(
            "invite_link", action,
            "Convites de outros servidores não são permitidos aqui.",
            warn_message,
        )
    if settings.get("block_links") and _LINK_RE.search(text):
        return AutomodDecision(
            "link", action, "Links não são permitidos neste servidor.",
            warn_message,
        )
    max_mentions = int(settings.get("max_mentions") or 0)
    if max_mentions and len(_MENTION_RE.findall(text)) > max_mentions:
        return AutomodDecision(
            "mention_spam", action,
            f"Menções demais numa mensagem só (limite: {max_mentions}).",
            warn_message,
        )
    return None


# --- Repositories (mesmo padrão de bot/registry.py) -----------------------------


def _concrete(base: type, entity: type, collection: str, name: str) -> type:
    return type(name, (base,), {"entity": entity, "collection_name": collection})


_ENTITIES = (
    ("GuildModuleConfig", GuildModuleConfig, "guild_module_configs"),
    ("SupportTicket", SupportTicket, "support_tickets"),
    ("Announcement", Announcement, "announcements"),
    ("ModerationCase", ModerationCase, "moderation_cases"),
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
