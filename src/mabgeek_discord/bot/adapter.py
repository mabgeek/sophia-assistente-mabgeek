"""Adaptador discord.py (Gateway) — import preguiçoso, fora do núcleo testável.

Decisão de arquitetura: a stdlib do Python não tem cliente WebSocket, e o
Gateway exige heartbeat, reconexão com resume e tratamento de intents.
Reimplementar isso à mão seria frágil; ``discord.py`` é o padrão de mercado.
Ele entra como dependência **opcional** (``pip install ".[bot]"``): CLI, MVP
e SSO continuam só com a stdlib. Ver ``docs/bot-online.md``.

Intents mínimas: ``guilds`` (presença/servidores), ``guild_messages``
(receber mensagens), ``guild_reactions`` (cargos por reação; eventos raw,
funcionam mesmo com a mensagem fora do cache) e as privilegiadas
``message_content`` (ler ``!ping`` em servidores) e ``guild_members``
(eventos de entrada/saída de membros), ativáveis no Developer Portal
(Privileged Gateway Intents). Button roles chegam por interações e não
exigem intent privilegiada. Se a intent de membros estiver desligada no
portal, o Discord recusa a conexão: ``run_bot`` detecta, registra o aviso
e sobe de novo sem ela — o bot não quebra, só fica sem boas-vindas/
despedida até ligarem "Server Members Intent".
"""

from __future__ import annotations

import logging
from dataclasses import replace

from .config import BotConfig
from .domain import IncomingMessage
from .guilds import GuildConfigService
from .member_events import MemberEvent, MemberEventKind
from .reaction_roles import ReactionRoleService, emoji_from_event
from .roles import ToggleAction, UnknownCustomIdError
from .storage import create_repositories
from .service import SophiaBotService

logger = logging.getLogger("mabgeek_discord.bot")


def build_service(config: BotConfig) -> SophiaBotService:
    """Monta o service com o backend de persistência do ambiente.

    JSON local (fallback da VM), MongoDB, relacional ou hybrid — a escolha
    é só por variáveis de ambiente (docs/database.md).
    """
    from .roles import RoleToggleService

    storage = replace(
        config.storage,
        guild_configs_file=config.guild_configs_file,
        reaction_roles_file=config.reaction_roles_file,
        button_roles_file=config.button_roles_file,
        button_role_bindings=config.button_role_bindings,
    )
    repositories = create_repositories(storage)
    logger.info("Persistência da Sophia: backend %s", repositories.backend)
    return SophiaBotService(
        prefix=config.prefix,
        role_service=RoleToggleService(repositories.button_roles),
        guild_service=GuildConfigService(
            repositories.guild_configs, default_prefix=config.prefix
        ),
        reaction_service=ReactionRoleService(repositories.reaction_roles),
        module_config_repository=repositories.module_configs,
        moderation_case_repository=repositories.moderation_cases,
    )


def intents_for(
    config: BotConfig, *, members_intent: bool | None = None
):  # -> discord.Intents (import preguiçoso)
    """Intents mínimas do Gateway para as funcionalidades atuais."""
    import discord

    intents = discord.Intents.none()
    intents.guilds = True
    intents.guild_messages = True
    intents.guild_reactions = True  # cargos por reação (raw add/remove)
    intents.message_content = config.message_content_intent
    # Entrada/saída de membros (privilegiada); members_intent=False é o
    # fallback quando ela está desligada no Developer Portal.
    intents.members = (  # Server Members Intent (guild_members no Gateway)

        config.members_intent if members_intent is None else members_intent
    )
    return intents


def build_client(
    config: BotConfig,
    service: SophiaBotService | None = None,
    *,
    members_intent: bool | None = None,
):
    """Cria o cliente do Gateway (não conecta; quem chama decide)."""
    import discord

    svc = service or build_service(config)

    from discord import app_commands

    class SophiaClient(discord.Client):
        """Cliente fino: traduz eventos do Gateway para o service."""

        def __init__(self, **kwargs) -> None:
            super().__init__(**kwargs)
            self.tree = app_commands.CommandTree(self)
            self._register_slash_commands()

        def _register_slash_commands(self) -> None:
            @self.tree.command(
                name="embed",
                description="Publica um embed único (gerenciar mensagens/servidor)",
            )
            @app_commands.describe(
                titulo="Título do embed",
                descricao="Descrição do embed",
                cor="Cor da linha lateral (ex.: #5865F2 ou azul)",
                imagem="URL da imagem do embed",
                rodape="Texto do rodapé",
                imagem_rodape="URL da imagem do rodapé",
            )
            async def embed_command(
                interaction: discord.Interaction,
                titulo: str,
                descricao: str = "",
                cor: str = "",
                imagem: str = "",
                rodape: str = "",
                imagem_rodape: str = "",
            ) -> None:
                permissions = getattr(interaction.user, "guild_permissions", None)
                reply = svc.handle_embed_command(
                    guild_id=interaction.guild.id if interaction.guild else None,
                    can_manage=bool(permissions and (
                        permissions.manage_messages or permissions.manage_guild)),
                    spec_kwargs={
                        "title": titulo, "description": descricao,
                        "color": cor or None, "image_url": imagem,
                        "footer_text": rodape,
                        "footer_image_url": imagem_rodape,
                    },
                )
                if reply is None:
                    await interaction.response.send_message(
                        "O comando de embed está desligado neste servidor.",
                        ephemeral=True)
                elif reply.embed is not None:
                    await interaction.response.send_message(
                        embed=discord.Embed.from_dict(reply.embed))
                else:
                    await interaction.response.send_message(
                        reply.text, ephemeral=True)

            @self.tree.command(
                name="help", description="Ajuda da Sophia (canal de comandos)")
            async def help_command(interaction: discord.Interaction) -> None:
                reply = svc.handle_help_command(
                    guild_id=interaction.guild.id if interaction.guild else None,
                    channel_id=interaction.channel.id if interaction.channel else None,
                )
                if reply is None:
                    await interaction.response.send_message(
                        "Ajuda em cooldown neste canal; tente de novo em "
                        "alguns segundos.", ephemeral=True)
                else:
                    await interaction.response.send_message(reply.text)

        async def setup_hook(self) -> None:
            # Publica /embed; falha de sync não derruba o bot (!embed segue).
            try:
                await self.tree.sync()
            except discord.HTTPException:
                logger.warning("Não consegui sincronizar o slash /embed.")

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

        async def on_member_join(self, member: discord.Member) -> None:
            await self._handle_member_event(member, MemberEventKind.JOIN)

        async def on_member_remove(self, member: discord.Member) -> None:
            await self._handle_member_event(member, MemberEventKind.LEAVE)

        async def _handle_member_event(
            self, member: discord.Member, kind: MemberEventKind
        ) -> None:
            """Boas-vindas/despedida no canal configurado no painel."""
            guild = member.guild
            avatar = member.display_avatar
            message = svc.handle_member_event(
                MemberEvent(
                    kind=kind,
                    guild_id=guild.id,
                    guild_name=guild.name,
                    user_id=member.id,
                    user_name=str(member),
                    display_name=member.display_name,
                    avatar_url=str(avatar.url) if avatar else "",
                    member_count=guild.member_count,
                    is_bot=bool(member.bot),
                )
            )
            if message is None:
                return
            channel = guild.get_channel(message.channel_id)
            if channel is None:
                try:
                    channel = await self.fetch_channel(message.channel_id)
                except discord.HTTPException:
                    channel = None
            if channel is None or not hasattr(channel, "send"):
                logger.warning(
                    "Canal %s de boas-vindas/despedida não encontrado no "
                    "servidor %s; confira a configuração no painel.",
                    message.channel_id, guild.id,
                )
                return
            try:
                await channel.send(embed=discord.Embed.from_dict(message.embed))
            except discord.Forbidden:
                logger.warning(
                    "Sem permissão para postar no canal %s do servidor %s "
                    "(Enviar mensagens / Inserir links).",
                    message.channel_id, guild.id,
                )
            except discord.HTTPException:
                logger.warning(
                    "Discord recusou o embed de entrada/saída no canal %s "
                    "do servidor %s.", message.channel_id, guild.id,
                )

        async def on_message(self, message: discord.Message) -> None:
            permissions = getattr(message.author, "guild_permissions", None)
            incoming = IncomingMessage(
                content=message.content or "",
                author_is_bot=bool(message.author.bot),
                mentions_bot=self.user is not None and self.user in message.mentions,
                guild_name=message.guild.name if message.guild else None,
                guild_id=message.guild.id if message.guild else None,
                author_can_manage_messages=bool(
                    permissions and permissions.manage_messages),
                author_can_manage_guild=bool(
                    permissions and permissions.manage_guild),
                channel_id=message.channel.id,
            )
            decision = svc.check_automod(
                incoming, author_id=message.author.id,
                author_name=str(message.author),
            )
            if decision is not None:
                if decision.action == "delete":
                    try:
                        await message.delete()
                    except discord.HTTPException:
                        logger.warning(
                            "Automod: sem permissão para apagar mensagem "
                            "no canal %s (Gerenciar mensagens?).",
                            message.channel.id,
                        )
                try:
                    await message.channel.send(
                        f"{message.author.mention} {decision.reason}"
                        + (f" {decision.warn_message}" if decision.warn_message else "")
                    )
                except discord.HTTPException:
                    pass
                return
            reply = svc.handle_message(
                incoming,
                guild_count=len(self.guilds),
                latency_ms=self.latency * 1000 if self.latency == self.latency else None,
            )
            if reply is None:
                return
            try:
                if reply.embed is not None:
                    await message.channel.send(
                        embed=discord.Embed.from_dict(reply.embed))
                elif reply.text:
                    await message.channel.send(reply.text)
            except discord.Forbidden:
                logger.warning(
                    "Sem permissão para postar no canal %s (Enviar mensagens "
                    "/ Inserir links).", message.channel.id,
                )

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


    return SophiaClient(intents=intents_for(config, members_intent=members_intent))


def run_bot(config: BotConfig) -> None:
    """Sobe o processo persistente (bloqueante) — fica online até ser parado.

    Fallback da intent de membros: se "Server Members Intent" estiver
    desligada no Developer Portal, o Discord recusa a conexão
    (PrivilegedIntentsRequired). Nesse caso o bot sobe de novo sem a
    intent — online, mas sem eventos de entrada/saída de membros.
    """
    import discord

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    service = build_service(config)
    try:
        # discord.py cuida de heartbeat/reconexão; token só vem do ambiente.
        build_client(config, service).run(config.token, log_handler=None)
    except discord.PrivilegedIntentsRequired:
        if not config.members_intent:
            raise
        logger.warning(
            "Intent de membros desligada no Developer Portal: subindo sem "
            "eventos de entrada/saída de membros. Ligue 'Server Members "
            "Intent' em Developer Portal → Sophia → Bot → Privileged "
            "Gateway Intents e reinicie o bot para ativar boas-vindas/"
            "despedida."
        )
        build_client(config, service, members_intent=False).run(
            config.token, log_handler=None
        )
