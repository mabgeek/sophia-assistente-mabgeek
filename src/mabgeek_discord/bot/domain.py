"""Domínio do bot online da Sophia: comandos e respostas, sem discord.py.

Lógica pura (Ports & Adapters): o adaptador do Gateway traduz eventos do
Discord para :class:`IncomingMessage` e envia de volta o :class:`Reply`.
Assim, toda a regra é testável sem rede, sem token e sem discord.py.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class BotCommand(Enum):
    """Comandos simples reconhecidos pelo bot."""

    PING = "ping"
    STATUS = "status"
    HELP = "help"


@dataclass(frozen=True)
class IncomingMessage:
    """Mensagem recebida, já traduzida pelo adaptador."""

    content: str
    author_is_bot: bool = False
    mentions_bot: bool = False
    guild_name: str | None = None
    guild_id: int | None = None  # None = DM; preenchido = servidor (multi-guild)


@dataclass(frozen=True)
class Reply:
    """Resposta que o adaptador deve enviar no mesmo canal."""

    text: str


_MENTION_RE = re.compile(r"<@!?\d+>")


def parse_command(content: str, prefix: str = "!") -> BotCommand | None:
    """Reconhece ``<prefixo>ping|status|help`` (também ``ajuda``) no início do texto."""
    text = _MENTION_RE.sub("", content or "").strip()
    if not text.startswith(prefix):
        return None
    rest = text[len(prefix):].strip()
    word = rest.split(maxsplit=1)[0].lower() if rest else ""
    aliases = {"ping": BotCommand.PING, "status": BotCommand.STATUS,
               "help": BotCommand.HELP, "ajuda": BotCommand.HELP}
    return aliases.get(word)


def help_text(prefix: str = "!") -> str:
    """Texto de ajuda (pt-BR) com os comandos disponíveis."""
    return (
        "Olá! Eu sou a **Sophia — Assistente MabGeek** 🤖\n"
        f"• `{prefix}ping` — testa se estou online\n"
        f"• `{prefix}status` — mostra meu status\n"
        f"• `{prefix}help` — esta ajuda\n"
        "Também respondo quando me mencionam e cuido dos botões de cargo."
    )


def status_text(guild_count: int | None = None, latency_ms: float | None = None) -> str:
    """Texto de status; contadores entram só quando o adaptador os conhece."""
    parts = ["✅ Sophia online e conectada ao Gateway do Discord."]
    if guild_count is not None:
        parts.append(f"Servidores: {guild_count}.")
    if latency_ms is not None:
        parts.append(f"Latência: {latency_ms:.0f} ms.")
    return " ".join(parts)
