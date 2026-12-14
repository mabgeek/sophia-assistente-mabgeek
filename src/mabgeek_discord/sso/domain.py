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


@dataclass(frozen=True)
class Session:
    """Sessão autenticada da Sophia (conteúdo do cookie assinado)."""

    user: DiscordUser
    issued_at: int
    expires_at: int

    def is_expired(self, now: int) -> bool:
        return now >= self.expires_at
