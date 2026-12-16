"""Sophia — Assistente Mab Geek: cliente da API REST do Discord (v10).

Leitura (guilds/canais/mensagens/anexos) + escrita mínima do painel:
publicar a mensagem de um painel de cargos por reação e adicionar as
reações dela, sempre com o token do bot só no back-end.

Versão do pacote: 0.1.0 (versionamento semântico; ver CHANGELOG.md).
O token do bot é lido somente da variável de ambiente DISCORD_BOT_TOKEN.
Nunca é hardcoded e nunca é logado/impresso.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# --- Constantes da integração -------------------------------------------------
# Versão da API REST oficial do Discord utilizada pela Sophia.
API_BASE = "https://discord.com/api/v10"
TOKEN_ENV = "DISCORD_BOT_TOKEN"
USER_AGENT = "SophiaAssistenteMabGeek (https://mabgeek, 0.1.0)"


class MissingTokenError(RuntimeError):
    """DISCORD_BOT_TOKEN não definido."""


class DiscordAPIError(RuntimeError):
    """Erro retornado pela API do Discord (status HTTP + corpo resumido)."""
    def __init__(self, status: int, body: str) -> None:
        self.status = status
        super().__init__(f"Discord API respondeu {status}: {body[:300]}")


@dataclass(frozen=True)
class HttpRequest:
    """Requisição HTTP imutável; facilita testes com transporte falso."""
    method: str
    url: str
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes | None = None


# Transporte injetável para testes: recebe a requisição, devolve bytes do corpo.
Transport = Callable[[HttpRequest], bytes]


def _urllib_transport(request: HttpRequest) -> bytes:
    """Transporte real via urllib; converte erro HTTP em DiscordAPIError."""
    req = urllib.request.Request(
        request.url, data=request.body, method=request.method, headers=request.headers
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:  # noqa: S310 (https fixo)
            return response.read()
    except urllib.error.HTTPError as exc:
        raise DiscordAPIError(exc.code, exc.read().decode("utf-8", "replace")) from exc


@dataclass(frozen=True)
class Guild:
    """Servidor (guild) do Discord do qual o bot participa."""
    id: str
    name: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Guild:
        return cls(id=str(data["id"]), name=data.get("name", ""))


@dataclass(frozen=True)
class Channel:
    """Canal de um servidor; ``type`` segue a numeração oficial do Discord."""
    id: str
    name: str
    type: int
    guild_id: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Channel:
        return cls(
            id=str(data["id"]),
            name=data.get("name", ""),
            type=int(data.get("type", 0)),
            guild_id=str(data["guild_id"]) if data.get("guild_id") else None,
        )


@dataclass(frozen=True)
class Role:
    """Cargo de um servidor; ``position`` define a hierarquia (maior = acima)."""
    id: str
    name: str
    position: int = 0
    color: int = 0
    managed: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Role:
        return cls(
            id=str(data["id"]),
            name=data.get("name", ""),
            position=int(data.get("position", 0)),
            color=int(data.get("color", 0)),
            managed=bool(data.get("managed", False)),
        )


@dataclass(frozen=True)
class Attachment:
    """Arquivo anexado a uma mensagem (roteiro, pauta, imagem etc.)."""
    id: str
    filename: str
    url: str
    size: int = 0
    content_type: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Attachment:
        return cls(
            id=str(data["id"]),
            filename=data.get("filename", "arquivo"),
            url=data["url"],
            size=int(data.get("size", 0)),
            content_type=data.get("content_type"),
        )


@dataclass(frozen=True)
class Message:
    """Mensagem lida de um canal, com autor, texto, data e anexos."""
    id: str
    channel_id: str
    author: str
    content: str
    timestamp: str
    attachments: tuple[Attachment, ...] = ()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Message:
        author = data.get("author") or {}
        return cls(
            id=str(data["id"]),
            channel_id=str(data.get("channel_id", "")),
            author=author.get("username", ""),
            content=data.get("content", ""),
            timestamp=data.get("timestamp", ""),
            attachments=tuple(Attachment.from_dict(a) for a in data.get("attachments", [])),
        )


def _safe_filename(name: str) -> str:
    """Sanitiza o nome do anexo, evitando caminho malicioso (path traversal)."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).name)
    return cleaned or "arquivo"


class DiscordClient:
    """Guilds, canais, mensagens, anexos, cargos e publicação de painéis."""

    def __init__(
        self,
        token: str | None = None,
        *,
        transport: Transport | None = None,
        api_base: str = API_BASE,
    ) -> None:
        resolved = token if token is not None else os.environ.get(TOKEN_ENV, "")
        if not resolved:
            raise MissingTokenError(
                f"Variável de ambiente {TOKEN_ENV} não definida. "
                "Guarde o token do bot no cofre seguro e exporte-o apenas no ambiente."
            )
        self._token = resolved
        self._transport = transport or _urllib_transport
        self._api_base = api_base.rstrip("/")

    def _request_json(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        payload: dict[str, Any] | None = None,
        audit_reason: str = "",
    ) -> Any:
        url = f"{self._api_base}{path}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        headers = {
            "Authorization": f"Bot {self._token}",
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        }
        if audit_reason:
            # Motivo no log de auditoria do próprio Discord (URL-encoded).
            headers["X-Audit-Log-Reason"] = urllib.parse.quote(
                audit_reason[:512], safe=""
            )
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = HttpRequest(method=method, url=url, headers=headers, body=body)
        raw = self._transport(request)
        if not raw:  # ex.: 204 ao adicionar reação
            return None
        return json.loads(raw.decode("utf-8"))

    def _get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._request_json("GET", path, params=params)

    def list_guilds(self) -> list[Guild]:
        """Guilds (servidores) das quais o bot participa."""
        return [Guild.from_dict(g) for g in self._get_json("/users/@me/guilds")]

    def list_channels(self, guild_id: str) -> list[Channel]:
        """Lista os canais de um servidor (somente leitura)."""
        data = self._get_json(f"/guilds/{guild_id}/channels")
        return [Channel.from_dict(c) for c in data]

    def list_messages(self, channel_id: str, limit: int = 50) -> list[Message]:
        """Lê as mensagens recentes de um canal (limite da API: 1 a 100)."""
        limit = max(1, min(limit, 100))
        data = self._get_json(f"/channels/{channel_id}/messages", {"limit": limit})
        return [Message.from_dict(m) for m in data]

    def list_roles(self, guild_id: str) -> list[Role]:
        """Cargos do servidor (para o painel escolher; somente leitura)."""
        data = self._get_json(f"/guilds/{guild_id}/roles")
        roles = [Role.from_dict(r) for r in data]
        return sorted(roles, key=lambda r: r.position, reverse=True)

    def get_message(self, channel_id: str, message_id: str) -> Message:
        """Uma mensagem pelo ID (validar mensagem existente do painel)."""
        data = self._get_json(f"/channels/{channel_id}/messages/{message_id}")
        return Message.from_dict(data)

    def create_message(
        self,
        channel_id: str,
        *,
        content: str | None = None,
        embeds: list[dict[str, Any]] | None = None,
    ) -> Message:
        """Publica mensagem como a Sophia (painel de cargos por reação)."""
        payload: dict[str, Any] = {}
        if content:
            payload["content"] = content
        if embeds:
            payload["embeds"] = embeds
        if not payload:
            raise ValueError("create_message exige content e/ou embeds.")
        data = self._request_json(
            "POST", f"/channels/{channel_id}/messages", payload=payload
        )
        return Message.from_dict(data)

    def add_reaction(self, channel_id: str, message_id: str, emoji_api_value: str) -> None:
        """A Sophia adiciona a própria reação (emoji Unicode ou ``nome:id``)."""
        encoded = urllib.parse.quote(emoji_api_value, safe="")
        self._request_json(
            "PUT",
            f"/channels/{channel_id}/messages/{message_id}/reactions/{encoded}/@me",
        )

    # --- moderação (painel; token do bot só no back-end) -------------------
    def timeout_member(
        self, guild_id: str, user_id: str, *, until_iso: str | None,
        reason: str = "",
    ) -> None:
        """Silencia (timeout) ou libera (``until_iso=None``) um membro."""
        payload: dict[str, Any] = {"communication_disabled_until": until_iso}
        self._request_json(
            "PATCH", f"/guilds/{guild_id}/members/{user_id}",
            payload=payload, audit_reason=reason,
        )

    def kick_member(self, guild_id: str, user_id: str, *, reason: str = "") -> None:
        """Remove um membro do servidor (ele pode voltar por convite)."""
        self._request_json(
            "DELETE", f"/guilds/{guild_id}/members/{user_id}",
            audit_reason=reason,
        )

    def ban_member(
        self, guild_id: str, user_id: str, *, reason: str = "",
        delete_message_seconds: int = 0,
    ) -> None:
        """Bane um usuário do servidor (sem apagar histórico por padrão)."""
        payload = {
            "delete_message_seconds": max(0, min(int(delete_message_seconds), 604800))
        }
        self._request_json(
            "PUT", f"/guilds/{guild_id}/bans/{user_id}",
            payload=payload, audit_reason=reason,
        )

    def fetch_attachment_bytes(self, attachment: Attachment) -> bytes:
        """Bytes do anexo via CDN; o token do bot NÃO é enviado."""
        request = HttpRequest(method="GET", url=attachment.url, headers={"User-Agent": USER_AGENT})
        return self._transport(request)

    def download_attachment(self, attachment: Attachment, dest_dir: str | Path) -> Path:
        """Baixa um anexo para dest_dir. O token NÃO vai para a CDN do Discord."""
        dest = Path(dest_dir)
        dest.mkdir(parents=True, exist_ok=True)
        target = dest / _safe_filename(attachment.filename)
        if target.exists():
            stem, suffix = target.stem, target.suffix
            target = dest / f"{stem}-{attachment.id}{suffix}"
        request = HttpRequest(method="GET", url=attachment.url, headers={"User-Agent": USER_AGENT})
        target.write_bytes(self._transport(request))
        return target

    def download_recent_attachments(
        self, channel_id: str, dest_dir: str | Path, limit: int = 50
    ) -> list[Path]:
        """Baixa todos os anexos das mensagens recentes de um canal."""
        paths: list[Path] = []
        for message in self.list_messages(channel_id, limit=limit):
            for attachment in message.attachments:
                paths.append(self.download_attachment(attachment, dest_dir))
        return paths
