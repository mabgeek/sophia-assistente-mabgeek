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
    EMBED = "embed"


@dataclass(frozen=True)
class IncomingMessage:
    """Mensagem recebida, já traduzida pelo adaptador."""

    content: str
    author_is_bot: bool = False
    mentions_bot: bool = False
    guild_name: str | None = None
    guild_id: int | None = None  # None = DM; preenchido = servidor (multi-guild)
    # Permissões do autor no servidor (o adaptador traduz do Discord):
    # o comando de embed exige gerenciar mensagens ou o servidor.
    author_can_manage_messages: bool = False
    author_can_manage_guild: bool = False
    channel_id: int | None = None  # canal da mensagem (regra anti-spam de menção)


@dataclass(frozen=True)
class Reply:
    """Resposta que o adaptador deve enviar no mesmo canal."""

    text: str
    embed: dict | None = None  # embed único (comando !embed//embed)


_MENTION_RE = re.compile(r"<@!?\d+>")


_ALIASES = {"ping": BotCommand.PING, "status": BotCommand.STATUS,
            "help": BotCommand.HELP, "ajuda": BotCommand.HELP,
            "embed": BotCommand.EMBED}


def parse_command_invocation(
    content: str, prefix: str = "!"
) -> tuple[BotCommand, str] | None:
    """Reconhece o comando e devolve também os argumentos (texto após ele)."""
    text = _MENTION_RE.sub("", content or "").strip()
    if not text.startswith(prefix):
        return None
    rest = text[len(prefix):].strip()
    if not rest:
        return None
    word, _, args = rest.partition(" ")
    command = _ALIASES.get(word.lower())
    if command is None:
        return None
    return command, args.strip()


def parse_command(content: str, prefix: str = "!") -> BotCommand | None:
    """Reconhece ``<prefixo>ping|status|help|embed`` (também ``ajuda``)."""
    invocation = parse_command_invocation(content, prefix)
    return invocation[0] if invocation else None


def help_text(prefix: str = "!") -> str:
    """Texto de ajuda (pt-BR) com os comandos disponíveis."""
    return (
        "Olá! Eu sou a **Sophia — Assistente MabGeek** 🤖\n"
        f"• `{prefix}ping` — testa se estou online\n"
        f"• `{prefix}status` — mostra meu status\n"
        f"• `{prefix}help` — esta ajuda\n"
        f"• `{prefix}embed Título | Descrição | cor: #5865F2` — publica um embed "
        "(só quem gerencia mensagens/servidor)\n"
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
