"""Domínio do SSO: usuário autenticado e sessão (sem framework, sem rede)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DiscordUser:
    """Usuário do Discord obtido via OAuth2 (escopo ``identify``)."""

    id: str
    username: str
    global_name: str | None = None
    avatar: str | None = None
    discriminator: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DiscordUser:
        return cls(
            id=str(data["id"]),
            username=data.get("username", ""),
            global_name=data.get("global_name"),
            avatar=data.get("avatar"),
            discriminator=data.get("discriminator"),
        )

    @property
    def display_name(self) -> str:
        return self.global_name or self.username

    @property
    def avatar_url(self) -> str | None:
        if not self.avatar:
            return None
        return f"https://cdn.discordapp.com/avatars/{self.id}/{self.avatar}.png"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "global_name": self.global_name,
            "display_name": self.display_name,
            "avatar_url": self.avatar_url,
        }


# Bits oficiais de permissão do Discord relevantes ao painel.
PERMISSION_ADMINISTRATOR = 1 << 3
PERMISSION_MANAGE_GUILD = 1 << 5  # "Gerenciar servidor"


@dataclass(frozen=True)
class UserGuild:
    """Servidor do usuário autenticado (escopo OAuth2 ``guilds``).

    ``permissions`` é o bitfield de permissões do usuário naquele servidor,
    como devolvido por ``GET /users/@me/guilds``. Só quem tem
    *Administrador* ou *Gerenciar servidor* (ou é o dono) pode configurar a
    Sophia naquele servidor pelo painel.
    """

    id: str
    name: str
    icon: str | None = None
    owner: bool = False
    permissions: int = 0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserGuild:
        return cls(
            id=str(data["id"]),
            name=data.get("name", ""),
            icon=data.get("icon"),
            owner=bool(data.get("owner", False)),
            permissions=int(data.get("permissions", 0)),
        )

    @property
    def can_manage(self) -> bool:
        """True se o usuário pode administrar a Sophia neste servidor."""
        return self.owner or bool(
            self.permissions & (PERMISSION_ADMINISTRATOR | PERMISSION_MANAGE_GUILD)
        )

    @property
    def icon_url(self) -> str | None:
        if not self.icon:
            return None
        return f"https://cdn.discordapp.com/icons/{self.id}/{self.icon}.png"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "icon_url": self.icon_url,
            "owner": self.owner,
            "permissions": str(self.permissions),
            "can_manage": self.can_manage,
        }


@dataclass(frozen=True)
class Session:
    """Sessão autenticada da Sophia (conteúdo do cookie assinado)."""

    user: DiscordUser
    issued_at: int
    expires_at: int
    session_id: str = ""  # liga o cookie ao estado server-side (painel)

    def is_expired(self, now: int) -> bool:
        return now >= self.expires_at
