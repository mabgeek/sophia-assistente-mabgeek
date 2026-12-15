"""Cargos por reação (reaction roles), comportamento inspirado no Carl-bot.

Um *painel* liga uma mensagem de um canal a pares emoji → cargo. Membros
reagem na mensagem e a Sophia dá/remove cargos conforme o modo do painel:

- ``normal``: reagir dá o cargo; remover a reação tira.
- ``unique``: como o normal, mas só um cargo do painel por vez (reagir em
  outro emoji troca o cargo).
- ``binding``: um só cargo do painel e sem remover livremente (remover a
  reação não tira o cargo; reagir em outro emoji não troca).
- ``verify``: reagir dá o cargo e a Sophia remove a reação do membro
  (útil para verificação/aceite de regras).
- ``drop``: reagir remove o cargo (opt-out) e a reação é removida.
- ``reversed``: reagir remove o cargo; remover a reação devolve.

Camadas (Ports & Adapters): domínio puro + serviço de regras + Repository
JSON compartilhado entre painel web (cria/edita/publica) e bot Gateway
(eventos raw de reação). Nenhum segredo aqui: só IDs públicos.

Pré-requisitos no servidor: cargos já existentes, Sophia com permissão
*Gerenciar cargos* e o cargo dela **acima** dos cargos atribuídos na
hierarquia (senão o Discord recusa com 403/Forbidden).
"""

from __future__ import annotations

import json
import re
import threading
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import quote

#: Limite oficial do Discord: 20 reações distintas por mensagem.
MAX_PAIRS_PER_PANEL = 20
MAX_TITLE = 256
MAX_DESCRIPTION = 2000
MAX_LABEL = 80

_CUSTOM_EMOJI_RE = re.compile(r"^<(a)?:([A-Za-z0-9_]{2,32}):(\d{5,25})>$")
_CUSTOM_KEY_RE = re.compile(r"^([A-Za-z0-9_]{2,32}):(\d{5,25})$")


class ReactionRoleMode(str, Enum):
    """Modos de painel (mesmos nomes usados pelo Carl-bot)."""

    NORMAL = "normal"
    UNIQUE = "unique"
    BINDING = "binding"
    VERIFY = "verify"
    DROP = "drop"
    REVERSED = "reversed"


@dataclass(frozen=True)
class EmojiRef:
    """Emoji Unicode (``name`` = o próprio emoji) ou customizado (nome + id)."""

    name: str
    id: int | None = None
    animated: bool = False

    @property
    def is_custom(self) -> bool:
        return self.id is not None

    @property
    def key(self) -> str:
        """Chave canônica de comparação: ``nome:id`` ou o emoji Unicode."""
        return f"{self.name}:{self.id}" if self.id is not None else self.name

    @property
    def display(self) -> str:
        """Como aparece numa mensagem do Discord (``<:nome:id>`` ou Unicode)."""
        if self.id is None:
            return self.name
        return f"<{'a' if self.animated else ''}:{self.name}:{self.id}>"

    @property
    def api_value(self) -> str:
        """Valor para a rota REST de reação (ainda sem URL-encode)."""
        return self.key

    def to_dict(self) -> dict[str, Any]:
        return {
            "emoji": self.display,
            "emoji_key": self.key,
            "emoji_name": self.name,
            "emoji_id": str(self.id) if self.id is not None else None,
            "animated": self.animated,
        }


def parse_emoji(raw: str) -> EmojiRef:
    """Aceita emoji Unicode, ``<:nome:id>``/``<a:nome:id>`` ou ``nome:id``.

    Levanta ValueError (mensagem pt-BR) para texto comum, que o Discord
    recusaria como reação.
    """
    text = (raw or "").strip()
    if not text:
        raise ValueError("emoji vazio: informe um emoji (ex.: 🎮 ou <:nome:123456789>).")
    match = _CUSTOM_EMOJI_RE.match(text)
    if match:
        return EmojiRef(name=match.group(2), id=int(match.group(3)),
                        animated=bool(match.group(1)))
    match = _CUSTOM_KEY_RE.match(text)
    if match:
        return EmojiRef(name=match.group(1), id=int(match.group(2)))
    if text.isascii() or any(ch.isspace() for ch in text) or len(text) > 16:
        raise ValueError(
            f"emoji inválido: {text!r}. Use um emoji Unicode (ex.: 🎮) ou um "
            "emoji customizado no formato <:nome:id>."
        )
    return EmojiRef(name=text)


def emoji_from_event(name: str, emoji_id: int | None, animated: bool = False) -> EmojiRef:
    """Emoji vindo de um evento raw do Gateway (nome + id opcional)."""
    return EmojiRef(name=name, id=emoji_id, animated=animated)


@dataclass(frozen=True)
class ReactionRolePair:
    """Par emoji → cargo de um painel."""

    emoji: EmojiRef
    role_id: int
    label: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.role_id, int) or self.role_id <= 0:
            raise ValueError(f"role_id deve ser inteiro positivo: {self.role_id!r}")
        if len(self.label) > MAX_LABEL:
            raise ValueError(f"label deve ter até {MAX_LABEL} caracteres.")

    def to_dict(self) -> dict[str, Any]:
        return {**self.emoji.to_dict(), "role_id": str(self.role_id),
                "label": self.label}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ReactionRolePair:
        emoji_raw = data.get("emoji") or data.get("emoji_key") or ""
        return cls(
            emoji=parse_emoji(str(emoji_raw)),
            role_id=int(data["role_id"]),
            label=str(data.get("label", "")),
        )


@dataclass(frozen=True)
class ReactionRolePanel:
    """Painel de cargos por reação de um servidor (uma mensagem)."""

    id: str
    guild_id: int
    channel_id: int
    pairs: tuple[ReactionRolePair, ...]
    mode: ReactionRoleMode = ReactionRoleMode.NORMAL
    title: str = "Cargos por reação"
    description: str = ""
    message_id: int | None = None

    def __post_init__(self) -> None:
        for name in ("guild_id", "channel_id"):
            value = getattr(self, name)
            if not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} deve ser inteiro positivo: {value!r}")
        if self.message_id is not None and (
            not isinstance(self.message_id, int) or self.message_id <= 0
        ):
            raise ValueError(f"message_id deve ser inteiro positivo: {self.message_id!r}")
        if not self.id.strip():
            raise ValueError("id do painel não pode ser vazio.")
        if not 1 <= len(self.pairs) <= MAX_PAIRS_PER_PANEL:
            raise ValueError(
                f"painel deve ter de 1 a {MAX_PAIRS_PER_PANEL} pares emoji → cargo "
                "(limite de reações por mensagem do Discord)."
            )
        keys = [pair.emoji.key for pair in self.pairs]
        if len(set(keys)) != len(keys):
            raise ValueError("emoji duplicado no painel: cada emoji só pode ter um cargo.")
        if len(self.title) > MAX_TITLE:
            raise ValueError(f"title deve ter até {MAX_TITLE} caracteres.")
        if len(self.description) > MAX_DESCRIPTION:
            raise ValueError(f"description deve ter até {MAX_DESCRIPTION} caracteres.")

    @property
    def role_ids(self) -> frozenset[int]:
        return frozenset(pair.role_id for pair in self.pairs)

    def pair_for_emoji(self, emoji_key: str) -> ReactionRolePair | None:
        for pair in self.pairs:
            if pair.emoji.key == emoji_key:
                return pair
        return None

    def embed_dict(self) -> dict[str, Any]:
        """Embed publicado pela Sophia ao criar a mensagem do painel."""
        lines = []
        if self.description.strip():
            lines.append(self.description.strip())
            lines.append("")
        for pair in self.pairs:
            label = f" — {pair.label}" if pair.label else ""
            lines.append(f"{pair.emoji.display} <@&{pair.role_id}>{label}")
        return {
            "title": self.title or "Cargos por reação",
            "description": "\n".join(lines)[:4096],
            "color": 0x5865F2,
            "footer": {"text": "Reaja para receber/remover o cargo · Sophia MabGeek"},
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "guild_id": str(self.guild_id),
            "channel_id": str(self.channel_id),
            "message_id": str(self.message_id) if self.message_id else None,
            "title": self.title,
            "description": self.description,
            "mode": self.mode.value,
            "pairs": [pair.to_dict() for pair in self.pairs],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ReactionRolePanel:
        return cls(
            id=str(data["id"]),
            guild_id=int(data["guild_id"]),
            channel_id=int(data["channel_id"]),
            message_id=int(data["message_id"]) if data.get("message_id") else None,
            title=str(data.get("title", "Cargos por reação")),
            description=str(data.get("description", "")),
            mode=ReactionRoleMode(str(data.get("mode", "normal"))),
            pairs=tuple(ReactionRolePair.from_dict(p) for p in data.get("pairs", [])),
        )


def new_panel_id() -> str:
    """ID curto e único do painel (não é snowflake; é interno da Sophia)."""
    return uuid.uuid4().hex[:12]


class ReactionRoleRepository(Protocol):
    """Porta de persistência dos painéis (Repository)."""

    def get(self, panel_id: str) -> ReactionRolePanel | None: ...
    def save(self, panel: ReactionRolePanel) -> None: ...
    def delete(self, panel_id: str) -> bool: ...
    def list_all(self) -> list[ReactionRolePanel]: ...
    def list_for_guild(self, guild_id: int) -> list[ReactionRolePanel]: ...
    def find_by_message(
        self, guild_id: int, channel_id: int, message_id: int
    ) -> ReactionRolePanel | None: ...


class InMemoryReactionRoleRepository:
    """Repository em memória (testes/desenvolvimento)."""

    def __init__(self, panels: Iterable[ReactionRolePanel] = ()) -> None:
        self._panels = {panel.id: panel for panel in panels}
        self._lock = threading.Lock()

    def get(self, panel_id: str) -> ReactionRolePanel | None:
        with self._lock:
            return self._panels.get(panel_id)

    def save(self, panel: ReactionRolePanel) -> None:
        with self._lock:
            self._panels[panel.id] = panel

    def delete(self, panel_id: str) -> bool:
        with self._lock:
            return self._panels.pop(panel_id, None) is not None

    def list_all(self) -> list[ReactionRolePanel]:
        with self._lock:
            return [self._panels[key] for key in sorted(self._panels)]

    def list_for_guild(self, guild_id: int) -> list[ReactionRolePanel]:
        return [p for p in self.list_all() if p.guild_id == guild_id]

    def find_by_message(self, guild_id, channel_id, message_id):
        for panel in self.list_all():
            if (panel.guild_id, panel.channel_id, panel.message_id) == (
                guild_id, channel_id, message_id
            ):
                return panel
        return None


class JsonFileReactionRoleRepository:
    """Repository em JSON (escrita atômica), compartilhado painel ↔ bot.

    Formato: lista de painéis (``reaction_roles.json``, fora do Git).
    Recarrega do disco a cada operação, como os demais repositories: o
    painel salva e o bot online já enxerga, sem reiniciar.
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = threading.Lock()
        self._panels: dict[str, ReactionRolePanel] = {}
        self._load()

    def _load(self) -> None:
        self._panels = {}
        if self._path.exists():
            raw = self._path.read_text(encoding="utf-8").strip()
            if raw:
                for item in json.loads(raw):
                    panel = ReactionRolePanel.from_dict(item)
                    self._panels[panel.id] = panel

    def _persist(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = [self._panels[key].to_dict() for key in sorted(self._panels)]
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        tmp.replace(self._path)

    def get(self, panel_id: str) -> ReactionRolePanel | None:
        with self._lock:
            self._load()
            return self._panels.get(panel_id)

    def save(self, panel: ReactionRolePanel) -> None:
        with self._lock:
            self._load()
            self._panels[panel.id] = panel
            self._persist()

    def delete(self, panel_id: str) -> bool:
        with self._lock:
            self._load()
            removed = self._panels.pop(panel_id, None) is not None
            if removed:
                self._persist()
            return removed

    def list_all(self) -> list[ReactionRolePanel]:
        with self._lock:
            self._load()
            return [self._panels[key] for key in sorted(self._panels)]

    def list_for_guild(self, guild_id: int) -> list[ReactionRolePanel]:
        return [p for p in self.list_all() if p.guild_id == guild_id]

    def find_by_message(self, guild_id, channel_id, message_id):
        for panel in self.list_all():
            if (panel.guild_id, panel.channel_id, panel.message_id) == (
                guild_id, channel_id, message_id
            ):
                return panel
        return None


@dataclass(frozen=True)
class ReactionRoleResult:
    """O que o adaptador deve aplicar no membro após uma reação."""

    panel_id: str
    mode: ReactionRoleMode
    add_role_ids: tuple[int, ...] = ()
    remove_role_ids: tuple[int, ...] = ()
    # True = apagar a reação do membro (verify/drop/binding recusado).
    remove_user_reaction: bool = False
    updated_role_ids: frozenset[int] = field(default_factory=frozenset)


class ReactionRoleService:
    """Regras puras dos modos; sem conhecer discord.py nem HTTP."""

    def __init__(self, repository: ReactionRoleRepository) -> None:
        self._repository = repository

    @property
    def repository(self) -> ReactionRoleRepository:
        return self._repository

    def handle_reaction(
        self,
        *,
        guild_id: int,
        channel_id: int,
        message_id: int,
        emoji: EmojiRef,
        added: bool,
        author_is_bot: bool,
        current_role_ids: Iterable[int],
    ) -> ReactionRoleResult | None:
        """Decide cargos a dar/remover; None = reação não é de painel nosso."""
        if author_is_bot:
            return None  # inclui as reações que a própria Sophia adiciona
        panel = self._repository.find_by_message(guild_id, channel_id, message_id)
        if panel is None:
            return None
        pair = panel.pair_for_emoji(emoji.key)
        if pair is None:
            return None
        roles = set(current_role_ids)
        add: set[int] = set()
        remove: set[int] = set()
        remove_reaction = False
        role_id = pair.role_id
        others = panel.role_ids - {role_id}

        if panel.mode is ReactionRoleMode.NORMAL:
            if added:
                add.add(role_id)
            else:
                remove.add(role_id)
        elif panel.mode is ReactionRoleMode.UNIQUE:
            if added:
                add.add(role_id)
                remove |= roles & others
            else:
                remove.add(role_id)
        elif panel.mode is ReactionRoleMode.BINDING:
            if added:
                if roles & others:
                    remove_reaction = True  # já escolheu outro; não troca
                else:
                    add.add(role_id)
            # Remover a reação NÃO tira o cargo (binding).
        elif panel.mode is ReactionRoleMode.VERIFY:
            if added:
                add.add(role_id)
                remove_reaction = True
        elif panel.mode is ReactionRoleMode.DROP:
            if added:
                remove.add(role_id)
                remove_reaction = True
        elif panel.mode is ReactionRoleMode.REVERSED:
            if added:
                remove.add(role_id)
            else:
                add.add(role_id)

        # Só pede o que realmente muda (evita chamadas/403 à toa).
        add -= roles
        remove &= roles
        updated = (roles | add) - remove
        return ReactionRoleResult(
            panel_id=panel.id,
            mode=panel.mode,
            add_role_ids=tuple(sorted(add)),
            remove_role_ids=tuple(sorted(remove)),
            remove_user_reaction=remove_reaction,
            updated_role_ids=frozenset(updated),
        )


def with_message(panel: ReactionRolePanel, message_id: int) -> ReactionRolePanel:
    """Cópia do painel já publicada (mensagem conhecida)."""
    return replace(panel, message_id=message_id)


def reaction_path(channel_id: int, message_id: int, emoji: EmojiRef) -> str:
    """Caminho REST para a Sophia adicionar a própria reação (URL-encoded)."""
    encoded = quote(emoji.api_value, safe="")
    return f"/channels/{channel_id}/messages/{message_id}/reactions/{encoded}/@me"
