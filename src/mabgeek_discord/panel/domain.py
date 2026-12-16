"""Domínio do painel: visão de servidor e validação das edições (sem rede)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..bot.commands import validate_disabled_commands
from ..bot.guilds import (
    MAX_EVENT_DESCRIPTION,
    MAX_EVENT_IMAGE_URL,
    MAX_EVENT_TITLE,
    GuildConfig,
    validate_prefix,
)
from ..bot.reaction_roles import (
    MAX_PAIRS_PER_PANEL,
    ReactionRoleMode,
    ReactionRolePair,
    ReactionRolePanel,
    new_panel_id,
    parse_emoji,
)
from ..bot.roles import CUSTOM_ID_PREFIX, RoleBinding, parse_custom_id
from ..sso.domain import UserGuild

MAX_MENTION_MESSAGE = 500
MAX_BINDINGS_PER_GUILD = 100
MAX_LABEL = 80

_BOOL_FIELDS = (
    "commands_enabled",
    "mention_reply_enabled",
    "button_roles_enabled",
    "reaction_roles_enabled",
    "welcome_enabled",
    "farewell_enabled",
)

# Eventos de entrada/saída: canal de destino de cada embed + aparência.
_EVENT_CHANNEL_FIELDS = (
    "welcome_channel_id", "farewell_channel_id", "mention_channel_id")
_EVENT_TEXT_FIELDS = {
    "welcome_title": MAX_EVENT_TITLE,
    "farewell_title": MAX_EVENT_TITLE,
    "welcome_description": MAX_EVENT_DESCRIPTION,
    "farewell_description": MAX_EVENT_DESCRIPTION,
}
_EVENT_COLOR_FIELDS = ("welcome_color", "farewell_color")
_EVENT_IMAGE_FIELDS = ("welcome_image_url", "farewell_image_url")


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
    allowed = {
        "prefix", "mention_message", "disabled_commands", *_BOOL_FIELDS,
        *_EVENT_CHANNEL_FIELDS, *_EVENT_TEXT_FIELDS,
        *_EVENT_COLOR_FIELDS, *_EVENT_IMAGE_FIELDS,
    }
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
    if "disabled_commands" in payload:
        try:
            changes["disabled_commands"] = list(
                validate_disabled_commands(payload["disabled_commands"]))
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
    for name in _BOOL_FIELDS:
        if name in payload:
            if not isinstance(payload[name], bool):
                raise PanelValidationError(f"{name} deve ser true ou false.")
            changes[name] = payload[name]
    for name in _EVENT_CHANNEL_FIELDS:
        if name in payload:
            raw = payload[name]
            if raw in (None, ""):
                changes[name] = None  # sem canal: nada é postado
            else:
                text = str(raw).strip()
                if not text.isdigit() or int(text) <= 0:
                    raise PanelValidationError(
                        f"{name} deve ser o ID numérico do canal ou null."
                    )
                changes[name] = int(text)
    for name, limit in _EVENT_TEXT_FIELDS.items():
        if name in payload:
            value = payload[name]
            if not isinstance(value, str) or len(value) > limit:
                raise PanelValidationError(
                    f"{name} deve ser texto de até {limit} caracteres."
                )
            changes[name] = value.strip()
    for name in _EVENT_COLOR_FIELDS:
        if name in payload:
            changes[name] = _parse_color(payload[name], name)
    for name in _EVENT_IMAGE_FIELDS:
        if name in payload:
            value = payload[name]
            if not isinstance(value, str) or len(value) > MAX_EVENT_IMAGE_URL or (
                value.strip()
                and not value.strip().startswith(("https://", "http://"))
            ):
                raise PanelValidationError(
                    f"{name} deve ser URL http(s) de imagem ou vazio."
                )
            changes[name] = value.strip()
    return changes


def _parse_color(raw: Any, field_name: str) -> int:
    """Cor do embed: inteiro 0–16777215 ou texto ``#RRGGBB`` (seletor da GUI)."""
    if isinstance(raw, bool):
        raise PanelValidationError(f"{field_name} deve ser #RRGGBB ou inteiro.")
    if isinstance(raw, int):
        color = raw
    elif isinstance(raw, str):
        text = raw.strip().lstrip("#")
        try:
            color = int(text, 16)
        except ValueError:
            raise PanelValidationError(
                f"{field_name} deve ser #RRGGBB ou inteiro."
            ) from None
        if len(text) != 6:
            raise PanelValidationError(f"{field_name} deve ser #RRGGBB ou inteiro.")
    else:
        raise PanelValidationError(f"{field_name} deve ser #RRGGBB ou inteiro.")
    if not 0 <= color <= 0xFFFFFF:
        raise PanelValidationError(f"{field_name} deve ficar entre 0 e 16777215.")
    return color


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


def _parse_snowflake(raw: object, field_name: str) -> int:
    text = str(raw or "").strip()
    if not text.isdigit() or int(text) <= 0:
        raise PanelValidationError(f"{field_name} deve ser o ID numérico do Discord.")
    return int(text)


def validate_reaction_panel_payload(
    payload: Any, guild_id: int, panel_id: str | None = None
) -> ReactionRolePanel:
    """Valida criação/edição de painel de cargos por reação.

    Corpo: ``{channel_id, message_id?, title?, description?, mode,
    pairs: [{emoji, role_id, label?}]}``. ``message_id`` vazio/ausente =
    a Sophia publica um embed novo ao publicar; preenchido = usa a
    mensagem existente (como no Carl-bot).
    """
    if not isinstance(payload, dict):
        raise PanelValidationError("Envie um objeto JSON com o painel.")
    allowed = {"channel_id", "message_id", "title", "description", "mode", "pairs"}
    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise PanelValidationError(f"Campos não editáveis: {', '.join(unknown)}.")
    channel_id = _parse_snowflake(payload.get("channel_id"), "channel_id")
    message_raw = payload.get("message_id")
    message_id = (
        None
        if message_raw in (None, "")
        else _parse_snowflake(message_raw, "message_id")
    )
    title = str(payload.get("title") or "Cargos por reação").strip()
    description = str(payload.get("description") or "").strip()
    mode_raw = str(payload.get("mode") or "normal").strip().lower()
    try:
        mode = ReactionRoleMode(mode_raw)
    except ValueError:
        modes = ", ".join(m.value for m in ReactionRoleMode)
        raise PanelValidationError(f"mode inválido: use um de {modes}.") from None
    raw_pairs = payload.get("pairs")
    if not isinstance(raw_pairs, list) or not raw_pairs:
        raise PanelValidationError(
            'Envie "pairs" com ao menos um par {"emoji", "role_id"}.'
        )
    if len(raw_pairs) > MAX_PAIRS_PER_PANEL:
        raise PanelValidationError(
            f"No máximo {MAX_PAIRS_PER_PANEL} pares por painel "
            "(limite de reações por mensagem do Discord)."
        )
    pairs: list[ReactionRolePair] = []
    for item in raw_pairs:
        if not isinstance(item, dict):
            raise PanelValidationError('Cada par deve ser {"emoji", "role_id", "label"}.')
        try:
            emoji = parse_emoji(str(item.get("emoji") or ""))
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
        role_id = _parse_snowflake(item.get("role_id"), "role_id")
        label = str(item.get("label") or "").strip()
        try:
            pairs.append(ReactionRolePair(emoji=emoji, role_id=role_id, label=label))
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
    try:
        return ReactionRolePanel(
            id=panel_id or new_panel_id(),
            guild_id=guild_id,
            channel_id=channel_id,
            message_id=message_id,
            title=title,
            description=description,
            mode=mode,
            pairs=tuple(pairs),
        )
    except ValueError as exc:
        raise PanelValidationError(str(exc)) from exc
