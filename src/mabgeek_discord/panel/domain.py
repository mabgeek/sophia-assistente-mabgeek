"""Domínio do painel: visão de servidor e validação das edições (sem rede)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..bot.guilds import GuildConfig, validate_prefix
from ..bot.roles import CUSTOM_ID_PREFIX, RoleBinding, parse_custom_id
from ..sso.domain import UserGuild

MAX_MENTION_MESSAGE = 500
MAX_BINDINGS_PER_GUILD = 100
MAX_LABEL = 80

_BOOL_FIELDS = (
    "commands_enabled",
    "mention_reply_enabled",
    "button_roles_enabled",
    "welcome_enabled",
)


class PanelValidationError(ValueError):
    """Entrada do painel inválida (HTTP 400), mensagem em pt-BR."""


@dataclass(frozen=True)
class PanelGuild:
    """Servidor na lista do painel: permissão do usuário × Sophia presente."""

    guild: UserGuild
    sophia_present: bool
    config: GuildConfig | None = None

    def to_dict(self) -> dict[str, Any]:
        data = self.guild.to_dict()
        data["sophia_present"] = self.sophia_present
        data["config"] = self.config.to_dict() if self.config else None
        return data


def parse_guild_id(raw: str) -> int:
    """guild_id da URL: snowflake numérico, senão erro de validação."""
    text = (raw or "").strip()
    if not text.isdigit() or int(text) <= 0:
        raise PanelValidationError("Servidor inválido.")
    return int(text)


def validate_config_update(payload: Any) -> dict[str, object]:
    """Valida o corpo de PUT /api/guilds/<id>/config (campos editáveis)."""
    if not isinstance(payload, dict) or not payload:
        raise PanelValidationError("Envie ao menos um campo para atualizar.")
    allowed = {"prefix", "mention_message", *_BOOL_FIELDS}
    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise PanelValidationError(f"Campos não editáveis: {', '.join(unknown)}.")
    changes: dict[str, object] = {}
    if "prefix" in payload:
        if not isinstance(payload["prefix"], str):
            raise PanelValidationError("prefix deve ser texto de 1 a 3 caracteres, sem espaço.")
        try:
            changes["prefix"] = validate_prefix(payload["prefix"])
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
    if "mention_message" in payload:
        message = payload["mention_message"]
        if not isinstance(message, str) or len(message) > MAX_MENTION_MESSAGE:
            raise PanelValidationError(
                f"mention_message deve ser texto de até {MAX_MENTION_MESSAGE} caracteres."
            )
        changes["mention_message"] = message.strip()
    for name in _BOOL_FIELDS:
        if name in payload:
            if not isinstance(payload[name], bool):
                raise PanelValidationError(f"{name} deve ser true ou false.")
            changes[name] = payload[name]
    return changes


def validate_bindings_update(payload: Any, guild_id: int) -> list[RoleBinding]:
    """Valida PUT /api/guilds/<id>/button-roles: lista completa do servidor.

    Aceita ``slug`` (ex.: ``gamer``) ou ``custom_id`` completo
    (``sophia:role:gamer``); ``role_id`` como texto ou número (snowflake).
    """
    if not isinstance(payload, dict) or not isinstance(payload.get("bindings"), list):
        raise PanelValidationError('Envie {"bindings": [ ... ]} com a lista completa.')
    items = payload["bindings"]
    if len(items) > MAX_BINDINGS_PER_GUILD:
        raise PanelValidationError(f"No máximo {MAX_BINDINGS_PER_GUILD} botões por servidor.")
    bindings: list[RoleBinding] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise PanelValidationError("Cada botão deve ser um objeto {slug, role_id, label}.")
        raw_id = str(item.get("custom_id") or item.get("slug") or "").strip()
        custom_id = raw_id if raw_id.startswith(CUSTOM_ID_PREFIX) else CUSTOM_ID_PREFIX + raw_id
        try:
            parse_custom_id(custom_id)
        except ValueError as exc:
            raise PanelValidationError(
                "slug inválido: use letras minúsculas, números, '-' ou '_' (ex.: gamer)."
            ) from exc
        if custom_id in seen:
            raise PanelValidationError(f"Botão duplicado: {custom_id}.")
        seen.add(custom_id)
        role_raw = str(item.get("role_id") or "").strip()
        if not role_raw.isdigit() or int(role_raw) <= 0:
            raise PanelValidationError("role_id deve ser o ID numérico do cargo no Discord.")
        label = str(item.get("label") or "").strip()
        if len(label) > MAX_LABEL:
            raise PanelValidationError(f"label deve ter até {MAX_LABEL} caracteres.")
        bindings.append(
            RoleBinding(custom_id=custom_id, role_id=int(role_raw), label=label, guild_id=guild_id)
        )
    return bindings


def binding_to_dict(binding: RoleBinding) -> dict[str, Any]:
    """Botão para a API: role_id como texto (snowflake não cabe em JS number)."""
    return {
        "custom_id": binding.custom_id,
        "slug": binding.custom_id[len(CUSTOM_ID_PREFIX):],
        "role_id": str(binding.role_id),
        "label": binding.label,
        "guild_id": str(binding.guild_id) if binding.guild_id else None,
    }
