"""Eventos de entrada/saída de membros: decisão pura, sem conhecer o Discord.

O adaptador do Gateway traduz ``on_member_join``/``on_member_remove`` para
:class:`MemberEvent`; aqui decidimos, a partir da :class:`GuildConfig` do
servidor, se algo deve ser postado, em qual canal e com qual embed.
Configuração (canal de destino de cada embed, textos, cor, imagem e
toggles) é editada no painel web e persistida no JSON por servidor
compartilhado painel ↔ bot. Ver ``docs/member-events.md``.

Variáveis nos textos: ``{usuario}`` (menção), ``{nome}`` (nome de
exibição), ``{servidor}`` e ``{membros}`` (total, quando conhecido).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .guilds import GuildConfig


class MemberEventKind(Enum):
    JOIN = "join"    # membro entrou (on_member_join)
    LEAVE = "leave"  # membro saiu/foi removido (on_member_remove)


@dataclass(frozen=True)
class MemberEvent:
    """Um membro entrou ou saiu de um servidor (traduzido do Gateway)."""

    kind: MemberEventKind
    guild_id: int
    guild_name: str
    user_id: int
    user_name: str = ""
    display_name: str = ""
    avatar_url: str = ""
    member_count: int | None = None
    is_bot: bool = False


@dataclass(frozen=True)
class MemberEventMessage:
    """O que postar: canal de destino + embed pronto (dict da API)."""

    channel_id: int
    embed: dict[str, object]


def render_template(template: str, event: MemberEvent) -> str:
    """Substitui {usuario}/{nome}/{servidor}/{membros}; resto fica como está."""
    nome = event.display_name or event.user_name or str(event.user_id)
    return (
        template.replace("{usuario}", f"<@{event.user_id}>")
        .replace("{nome}", nome)
        .replace("{servidor}", event.guild_name)
        .replace(
            "{membros}",
            str(event.member_count) if event.member_count is not None else "?",
        )
    )


def build_member_event_message(
    config: GuildConfig, event: MemberEvent
) -> MemberEventMessage | None:
    """Embed de boas-vindas/despedida, ou None para ficar em silêncio.

    Silêncio quando: o evento é de um bot (evita loop/spam, inclusive a
    própria Sophia entrando), o toggle daquele embed está desligado ou
    nenhum canal de destino foi definido no painel.
    """
    if event.is_bot:
        return None
    if event.kind is MemberEventKind.JOIN:
        enabled = config.welcome_enabled
        channel_id = config.welcome_channel_id
        title, description = config.welcome_title, config.welcome_description
        color, image_url = config.welcome_color, config.welcome_image_url
    else:
        enabled = config.farewell_enabled
        channel_id = config.farewell_channel_id
        title, description = config.farewell_title, config.farewell_description
        color, image_url = config.farewell_color, config.farewell_image_url
    if not enabled or channel_id is None:
        return None
    embed: dict[str, object] = {
        "title": render_template(title, event),
        "description": render_template(description, event),
        "color": color,
    }
    if event.avatar_url:
        embed["thumbnail"] = {"url": event.avatar_url}
    if image_url:
        embed["image"] = {"url": image_url}
    return MemberEventMessage(channel_id=channel_id, embed=embed)
