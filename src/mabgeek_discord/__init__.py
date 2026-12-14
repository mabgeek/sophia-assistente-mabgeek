"""Sophia — Assistente Mab Geek: integração somente leitura com o Discord (Projeto 001)."""

from .client import (
    Attachment,
    Channel,
    DiscordAPIError,
    DiscordClient,
    Guild,
    Message,
    MissingTokenError,
)

__all__ = [
    "Attachment",
    "Channel",
    "DiscordAPIError",
    "DiscordClient",
    "Guild",
    "Message",
    "MissingTokenError",
]
__version__ = "0.8.0"
