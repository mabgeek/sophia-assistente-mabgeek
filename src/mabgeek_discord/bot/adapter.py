"""Adaptador discord.py (Gateway) — import preguiçoso, fora do núcleo testável.

Decisão de arquitetura: a stdlib do Python não tem cliente WebSocket, e o
Gateway exige heartbeat, reconexão com resume e tratamento de intents.
Reimplementar isso à mão seria frágil; ``discord.py`` é o padrão de mercado.
Ele entra como dependência **opcional** (``pip install ".[bot]"``): CLI, MVP
e SSO continuam só com a stdlib. Ver ``docs/bot-online.md``.

Intents mínimas: ``guilds`` (presença/servidores), ``guild_messages``
(receber mensagens), ``guild_reactions`` (cargos por reação; eventos raw,
funcionam mesmo com a mensagem fora do cache) e, opcionalmente, a
privilegiada ``message_content`` (ler ``!ping`` em servidores; ativar no
Developer Portal). Button roles chegam por interações e não exigem intent
privilegiada. A intent privilegiada de membros NÃO é pedida: no evento de
remoção de reação o membro é buscado via REST (``fetch_member``).
"""

from __future__ import annotations

import logging

from .config import BotConfig
from .domain import IncomingMessage
from .guilds import GuildConfigService, JsonFileGuildConfigRepository
from .reaction_roles import (
    JsonFileReactionRoleRepository,
    ReactionRoleService,
    emoji_from_event,
)
from .roles import ToggleAction, UnknownCustomIdError, create_repository
from .service import SophiaBotService

logger = logging.getLogger("mabgeek_discord.bot")


def build_service(config: BotConfig) -> SophiaBotService:
    """Monta o service: button roles + configuração por servidor (JSON local)."""
    from .roles import RoleToggleService

    repository = create_repository(config.button_roles_file, config.button_role_bindings)
    guild_service = GuildConfigService(
        JsonFileGuildConfigRepository(config.guild_configs_file),
        default_prefix=config.prefix,
    )
    return SophiaBotService(
        prefix=config.prefix,
        role_service=RoleToggleService(repository),
        guild_service=guild_service,
        reaction_service=ReactionRoleService(
            JsonFileReactionRoleRepository(config.reaction_roles_file)
        ),
    )


def intents_for(config: BotConfig):  # -> discord.Intents (import preguiçoso)
    """Intents mínimas do Gateway para as funcionalidades atuais."""
    import discord

    intents = discord.Intents.none()
    intents.guilds = True
    intents.guild_messages = True
    intents.guild_reactions = True  # cargos por reação (raw add/remove)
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
            synced = svc.sync_known_guilds((guild.id, guild.name) for guild in self.guilds)
            logger.info(
                "Sophia online como %s (%s servidor(es), %s config(s) sincronizada(s))",
                self.user, len(self.guilds), synced,
            )

        async def on_guild_join(self, guild: discord.Guild) -> None:
            # Servidor novo: config com padrões seguros, sem mensagem automática.
            svc.handle_guild_join(guild.id, guild.name)
            logger.info("Sophia entrou no servidor %s (%s)", guild.name, guild.id)

        async def on_guild_remove(self, guild: discord.Guild) -> None:
            svc.handle_guild_remove(guild.id)
            logger.info("Sophia saiu do servidor %s (%s)", guild.name, guild.id)

        async def on_message(self, message: discord.Message) -> None:
            reply = svc.handle_message(
                IncomingMessage(
                    content=message.content or "",
                    author_is_bot=bool(message.author.bot),
                    mentions_bot=self.user is not None and self.user in message.mentions,
                    guild_name=message.guild.name if message.guild else None,
                    guild_id=message.guild.id if message.guild else None,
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
                result = svc.handle_button(
                    custom_id,
                    [role.id for role in member.roles],
                    guild_id=interaction.guild.id,
                )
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

        async def on_raw_reaction_add(self, payload) -> None:
            await self._handle_raw_reaction(payload, added=True)

        async def on_raw_reaction_remove(self, payload) -> None:
            await self._handle_raw_reaction(payload, added=False)

        async def _handle_raw_reaction(self, payload, *, added: bool) -> None:
            """Cargo por reação: traduz o evento raw e aplica o resultado."""
            if payload.guild_id is None or self.user is None:
                return  # DM não tem cargos
            if payload.user_id == self.user.id:
                return  # reações da própria Sophia (publicação do painel)
            guild = self.get_guild(payload.guild_id)
            if guild is None:
                return
            member = getattr(payload, "member", None)
            if member is None:
                member = guild.get_member(payload.user_id)
            if member is None:
                try:
                    member = await guild.fetch_member(payload.user_id)
                except discord.HTTPException:
                    return  # membro saiu do servidor, etc.
            if member.bot:
                return
            result = svc.handle_reaction(
                guild_id=payload.guild_id,
                channel_id=payload.channel_id,
                message_id=payload.message_id,
                emoji=emoji_from_event(
                    payload.emoji.name, payload.emoji.id,
                    bool(getattr(payload.emoji, "animated", False)),
                ),
                added=added,
                author_is_bot=False,
                current_role_ids=[role.id for role in member.roles],
            )
            if result is None:
                return
            me = guild.me
            can_manage = bool(
                me is not None and me.guild_permissions.manage_roles
            )
            for role_id, action in (
                [(r, "add") for r in result.add_role_ids]
                + [(r, "remove") for r in result.remove_role_ids]
            ):
                role = guild.get_role(role_id)
                if role is None:
                    logger.warning(
                        "Cargo %s do painel %s não existe mais no servidor %s",
                        role_id, result.panel_id, guild.id,
                    )
                    continue
                if not can_manage or (
                    me is not None and role.position >= me.top_role.position
                ):
                    logger.warning(
                        "Sem hierarquia/permissão para alterar o cargo %s no "
                        "servidor %s: confira Gerenciar cargos e deixe o cargo "
                        "da Sophia acima dos cargos do painel.",
                        role_id, guild.id,
                    )
                    continue
                try:
                    if action == "add":
                        await member.add_roles(role, reason="Cargo por reação Sophia")
                    else:
                        await member.remove_roles(
                            role, reason="Cargo por reação Sophia"
                        )
                except discord.Forbidden:
                    logger.warning(
                        "Discord recusou alterar o cargo %s no servidor %s "
                        "(hierarquia/permissão).", role_id, guild.id,
                    )
            if result.remove_user_reaction:
                channel = guild.get_channel(payload.channel_id)
                if channel is None:
                    try:
                        channel = await self.fetch_channel(payload.channel_id)
                    except discord.HTTPException:
                        channel = None
                if channel is not None:
                    try:
                        message = await channel.fetch_message(payload.message_id)
                        await message.remove_reaction(payload.emoji, member)
                    except discord.HTTPException:
                        logger.warning(
                            "Não consegui remover a reação do membro %s na "
                            "mensagem %s (permissão Gerenciar mensagens?).",
                            member.id, payload.message_id,
                        )


    return SophiaClient(intents=intents_for(config))


def run_bot(config: BotConfig) -> None:
    """Sobe o processo persistente (bloqueante) — fica online até ser parado."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    client = build_client(config)
    # discord.py cuida de heartbeat/reconexão; token só vem da configuração (ambiente).
    client.run(config.token, log_handler=None)
