"""Service do bot online: decide respostas e toggles, sem conhecer o Discord."""

from __future__ import annotations

from collections.abc import Iterable

from .domain import BotCommand, IncomingMessage, Reply, help_text, parse_command, status_text
from .roles import RoleToggleResult, RoleToggleService, is_button_role_custom_id


class SophiaBotService:
    """Regras do bot: comandos, menção e button roles."""

    def __init__(self, prefix: str = "!", role_service: RoleToggleService | None = None) -> None:
        self._prefix = prefix
        self._role_service = role_service

    @property
    def prefix(self) -> str:
        return self._prefix

    def handle_message(
        self,
        message: IncomingMessage,
        *,
        guild_count: int | None = None,
        latency_ms: float | None = None,
    ) -> Reply | None:
        """Devolve a resposta para uma mensagem, ou None para ficar em silêncio."""
        if message.author_is_bot:
            return None  # nunca responder a bots (evita loops)
        command = parse_command(message.content, self._prefix)
        if command is BotCommand.PING:
            text = "🏓 Pong!"
            if latency_ms is not None:
                text += f" Latência: {latency_ms:.0f} ms."
            return Reply(text)
        if command is BotCommand.STATUS:
            return Reply(status_text(guild_count, latency_ms))
        if command is BotCommand.HELP:
            return Reply(help_text(self._prefix))
        if message.mentions_bot:
            return Reply(help_text(self._prefix))
        return None

    def handle_button(
        self, custom_id: str | None, current_role_ids: Iterable[int]
    ) -> RoleToggleResult | None:
        """Toggle de button role; None se o botão não é de cargo.

        Levanta UnknownCustomIdError se o botão não tem cargo associado —
        o adaptador traduz isso numa resposta efêmera amigável.
        """
        if self._role_service is None or not is_button_role_custom_id(custom_id):
            return None
        return self._role_service.toggle(custom_id or "", current_role_ids)
