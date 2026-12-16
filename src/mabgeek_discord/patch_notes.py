"""Publicação das patch notes no canal de atualizações do servidor da Sophia.

Fluxo (ver ``docs/patch-notes.md``): a cada merge, a entrada nova entra em
``docs/patch-notes.md`` na mesma entrega; depois do merge, este módulo lê a
entrada mais recente do bloco "Não lançado" e a Sophia posta **uma embed
única** no canal de atualizações.

Segredos: nenhum aqui. O token do bot vem de ``DISCORD_BOT_TOKEN`` (cliente
existente) e o canal de ``SOPHIA_UPDATES_CHANNEL_ID``, só por ambiente —
nunca em código, documento, card ou chat.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .client import DiscordClient

CHANNEL_ENV = "SOPHIA_UPDATES_CHANNEL_ID"
DEFAULT_PATH = Path("docs/patch-notes.md")
EMBED_COLOR = 0x8B5CF6  # roxo da identidade da Sophia (linha lateral da embed)
TITLE_LIMIT = 256
DESCRIPTION_LIMIT = 4096

_ENTRY_RE = re.compile(r"^### (?P<title>.+)$", re.MULTILINE)


class PatchNotesError(RuntimeError):
    """Patch notes ausentes/sem entrada, ou configuração de publicação faltando."""


@dataclass(frozen=True)
class PatchNoteEntry:
    """Uma entrada do bloco 'Não lançado' (título já com data/PR)."""

    title: str
    body: str


def latest_entry(markdown: str) -> PatchNoteEntry:
    """Devolve a primeira entrada ``### ...`` do bloco 'Não lançado'."""
    start = markdown.find("## Não lançado")
    if start < 0:
        raise PatchNotesError("Bloco '## Não lançado' não encontrado nas patch notes.")
    section = markdown[start:]
    match = _ENTRY_RE.search(section)
    if not match:
        raise PatchNotesError("Nenhuma entrada '### ...' no bloco 'Não lançado'.")
    rest = section[match.end():]
    next_heading = re.search(r"^#{2,3} ", rest, re.MULTILINE)
    body = rest[: next_heading.start()] if next_heading else rest
    body = body.strip().strip("-").strip()
    if not body:
        raise PatchNotesError(f"Entrada '{match.group('title')}' está sem corpo.")
    return PatchNoteEntry(title=match.group("title").strip(), body=body)


def build_embed(entry: PatchNoteEntry) -> dict[str, Any]:
    """Monta a embed única da Sophia respeitando os limites do Discord."""
    description = entry.body
    if len(description) > DESCRIPTION_LIMIT:
        description = description[: DESCRIPTION_LIMIT - 1].rstrip() + "…"
    return {
        "title": f"📝 Atualização da Sophia — {entry.title}"[:TITLE_LIMIT],
        "description": description,
        "color": EMBED_COLOR,
        "footer": {"text": "Sophia — Assistente MabGeek · patch notes completas em docs/patch-notes.md"},
    }


def publish_latest(
    path: Path = DEFAULT_PATH,
    *,
    channel_id: str | None = None,
    client: DiscordClient | None = None,
) -> dict[str, Any]:
    """Posta a entrada mais recente no canal de atualizações; devolve o resumo.

    Falta de configuração é erro explícito (o que falta e onde configurar),
    nunca publicação silenciosa no canal errado.
    """
    if not path.exists():
        raise PatchNotesError(f"Arquivo de patch notes não encontrado: {path}")
    entry = latest_entry(path.read_text(encoding="utf-8"))
    embed = build_embed(entry)
    resolved_channel = channel_id or os.environ.get(CHANNEL_ENV, "").strip()
    if not resolved_channel:
        raise PatchNotesError(
            f"{CHANNEL_ENV} não definido: configure o ID do canal de "
            "atualizações do servidor da Sophia só no ambiente (.env da VM), "
            "nunca em código/documento/chat."
        )
    bot = client or DiscordClient()  # token só de DISCORD_BOT_TOKEN
    message = bot.create_message(resolved_channel, embeds=[embed])
    return {
        "published": True,
        "channel_id": resolved_channel,
        "message_id": message.id,
        "title": entry.title,
    }


def dry_run(path: Path = DEFAULT_PATH) -> dict[str, Any]:
    """Devolve a embed que seria postada, sem rede e sem segredo."""
    if not path.exists():
        raise PatchNotesError(f"Arquivo de patch notes não encontrado: {path}")
    entry = latest_entry(path.read_text(encoding="utf-8"))
    return {"published": False, "dry_run": True, "embeds": [build_embed(entry)]}
