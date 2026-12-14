"""Adaptador discord.py (Gateway) — import preguiçoso, fora do núcleo testável.

Decisão de arquitetura: a stdlib do Python não tem cliente WebSocket, e o
Gateway exige heartbeat, reconexão com resume e tratamento de intents.
Reimplementar isso à mão seria frágil; ``discord.py`` é o padrão de mercado.
Ele entra como dependência **opcional** (``pip install ".[bot]"``): CLI, MVP
e SSO continuam só com a stdlib. Ver ``docs/bot-online.md``.

Intents mínimas: ``guilds`` (presença/servidores), ``guild_messages``
(receber mensagens) e, opcionalmente, a privilegiada ``message_content``
(ler ``!ping`` em servidores; ativar no Developer Portal). Button roles
chegam por interações e não exigem intent privilegiada.
"""

from __future__ import annotations

import logging

from .config import BotConfig
from .domain import IncomingMessage
from .roles import ToggleAction, UnknownCustomIdError, create_repository
from .service import SophiaBotService

logger = logging.getLogger("mabgeek_discord.bot")


def build_service(config: BotConfig) -> SophiaBotService:
    """Monta o service com o repository de button roles da configuração."""
    from .roles import RoleToggleService

    repository = create_repository(config.button_roles_file, config.button_role_bindings)
    return SophiaBotService(prefix=config.prefix, role_service=RoleToggleService(repository))


def intents_for(config: BotConfig):  # -> discord.Intents (import preguiçoso)
    """Intents mínimas do Gateway para as funcionalidades atuais."""
    import discord

    intents = discord.Intents.none()
    intents.guilds = True
    intents.guild_messages = True
    intents.message_content = config.message_content_intent
    return intents


def build_client(config: BotConfig, service: SophiaBotService | None = None):
    """Cria o cliente do Gateway (não conecta; quem chama decide)."""
    import discord

    svc = service or build_service(config)

    class SophiaClient(discord.Client):
        """Cliente fino: traduz eventos do Gateway para o service."""

        async def on_ready(self) -> None:
            await self.change_presence(
                status=discord.Status.online,
                activity=discord.Game(name=config.presence),
            )
            logger.info("Sophia online como %s (%s servidor(es))", self.user, len(self.guilds))

        async def on_message(self, message: discord.Message) -> None:
            reply = svc.handle_message(
                IncomingMessage(
                    content=message.content or "",
                    author_is_bot=bool(message.author.bot),
                    mentions_bot=self.user is not None and self.user in message.mentions,
                    guild_name=message.guild.name if message.guild else None,
                ),
                guild_count=len(self.guilds),
                latency_ms=self.latency * 1000 if self.latency == self.latency else None,
            )
            if reply is not None:
                await message.channel.send(reply.text)

        async def on_interaction(self, interaction: discord.Interaction) -> None:
            if interaction.type is not discord.InteractionType.component:
                return
            custom_id = (interaction.data or {}).get("custom_id")
            member = interaction.user
            if not isinstance(member, discord.Member) or interaction.guild is None:
                return  # fora de servidor, ou botão que não é nosso: silêncio
            try:
                result = svc.handle_button(custom_id, [role.id for role in member.roles])
            except UnknownCustomIdError:
                await interaction.response.send_message(
                    "Este botão ainda não tem um cargo associado. "
                    "Avise a equipe MabGeek, por favor.",
                    ephemeral=True,
                )
                return
            if result is None:
                return
            role = interaction.guild.get_role(result.role_id)
            if role is None:
                await interaction.response.send_message(
                    "O cargo deste botão não existe mais no servidor.", ephemeral=True
                )
                return
            try:
                if result.action is ToggleAction.ADDED:
                    await member.add_roles(role, reason="Button role Sophia")
                else:
                    await member.remove_roles(role, reason="Button role Sophia")
            except discord.Forbidden:
                await interaction.response.send_message(
                    "Não tenho permissão para alterar esse cargo. "
                    "Confira se meu cargo está acima dele na hierarquia do servidor.",
                    ephemeral=True,
                )
                return
            await interaction.response.send_message(result.message_pt_br, ephemeral=True)

    return SophiaClient(intents=intents_for(config))


def run_bot(config: BotConfig) -> None:
    """Sobe o processo persistente (bloqueante) — fica online até ser parado."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    client = build_client(config)
    # discord.py cuida de heartbeat/reconexão; token só vem da configuração (ambiente).
    client.run(config.token, log_handler=None)
