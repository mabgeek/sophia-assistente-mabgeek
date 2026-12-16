"""Service do bot online: decide respostas e toggles, sem conhecer o Discord.

Multi-servidor: com um :class:`GuildConfigService` ligado, cada servidor usa
suas próprias preferências (prefixo, comandos/menções/button roles ligados
ou não). Sem ele — ou em DM — vale o comportamento global de sempre, então
nada muda para quem já usa a Sophia num servidor só.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable

from .domain import (
    BotCommand,
    IncomingMessage,
    Reply,
    help_text,
    parse_command_invocation,
    status_text,
)
from .embed_command import EmbedCommandError, EmbedSpec, build_embed_spec, parse_embed_args
from .domain import BotCommand, IncomingMessage, Reply, help_text, parse_command, status_text
from .guild_modules import (
    AutomodDecision,
    ModerationCase,
    evaluate_automod,
    new_case_id,
)
from .guilds import GuildConfig, GuildConfigService
from .member_events import MemberEvent, MemberEventMessage, build_member_event_message
from .reaction_roles import EmojiRef, ReactionRoleResult, ReactionRoleService
from .roles import RoleToggleResult, RoleToggleService, is_button_role_custom_id


#: Cooldown da ajuda por canal (anti-spam): segundos entre respostas.
HELP_COOLDOWN_SECONDS = 30.0


class SophiaBotService:
    """Regras do bot: comandos, menção, button roles e entrada/saída de servidores."""

    def __init__(
        self,
        prefix: str = "!",
        role_service: RoleToggleService | None = None,
        guild_service: GuildConfigService | None = None,
        reaction_service: ReactionRoleService | None = None,
        clock: Callable[[], float] = time.monotonic,
        help_cooldown_seconds: float = HELP_COOLDOWN_SECONDS,
        module_config_repository=None,
        moderation_case_repository=None,
    ) -> None:
        self._prefix = prefix
        self._role_service = role_service
        self._guild_service = guild_service
        self._reaction_service = reaction_service
        self._clock = clock
        self._help_cooldown = help_cooldown_seconds
        self._help_last_at: dict[tuple[int | None, int | None], float] = {}
        # Módulos por servidor (moderação/automod): config relida a cada
        # mensagem, como a GuildConfig — o que o painel salva vale já.
        self._module_configs = module_config_repository
        self._moderation_cases = moderation_case_repository

    @property
    def prefix(self) -> str:
        return self._prefix

    def _guild_config(self, guild_id: int | None, guild_name: str = "") -> GuildConfig | None:
        if guild_id is None or self._guild_service is None:
            return None
        return self._guild_service.get_or_create(guild_id, guild_name)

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
        config = self._guild_config(message.guild_id, message.guild_name or "")
        prefix = config.prefix if config is not None else self._prefix
        invocation = parse_command_invocation(message.content, prefix)
        if invocation is not None:
            command, args = invocation
            if config is not None and not config.command_enabled(command.value):
                return None  # desligado neste servidor (geral ou por comando)
            if command is BotCommand.EMBED:
                return self._embed_reply(
                    guild_id=message.guild_id,
                    can_manage=(
                        message.author_can_manage_messages
                        or message.author_can_manage_guild
                    ),
                    args=args, prefix=prefix,
                )
            if command is BotCommand.PING:
                text = "🏓 Pong!"
                if latency_ms is not None:
                    text += f" Latência: {latency_ms:.0f} ms."
                return Reply(text)
            if command is BotCommand.STATUS:
                return Reply(status_text(guild_count, latency_ms))
            return self._help_reply(config, prefix, message.channel_id,
                                    message.guild_id)
        if message.mentions_bot:
            if config is not None and not config.mention_reply_enabled:
                return None
            # Anti-spam (Sr. Cléo): em servidor, só responde a menção no
            # canal configurado (mention_channel_id); sem canal, silêncio.
            if config is not None and (
                config.mention_channel_id is None
                or message.channel_id != config.mention_channel_id
            ):
                return None
            if config is not None and config.mention_message.strip():
                return Reply(config.mention_message.strip())
            return self._help_reply(config, prefix, message.channel_id,
                                    message.guild_id)
        return None

    def _help_reply(self, config, prefix, channel_id, guild_id) -> Reply | None:
        """Ajuda completa só no canal de comandos; com cooldown por canal.

        Canal de comandos = ``mention_channel_id`` do servidor. Fora dele
        (quando configurado), resposta curta apontando o canal. Dentro do
        cooldown, silêncio — nada de spam de ajuda.
        """
        key = (guild_id, channel_id)
        now = self._clock()
        last = self._help_last_at.get(key)
        if last is not None and now - last < self._help_cooldown:
            return None
        self._help_last_at[key] = now
        if (
            config is not None
            and config.mention_channel_id is not None
            and channel_id != config.mention_channel_id
        ):
            return Reply(
                f"Use `{prefix}help` no canal de comandos "
                f"<#{config.mention_channel_id}>.")
        return Reply(help_text(prefix))

    def handle_help_command(
        self, *, guild_id: int | None, channel_id: int | None,
    ) -> Reply | None:
        """``/help`` (slash): mesma regra de canal/cooldown do ``!help``."""
        config = self._guild_config(guild_id)
        if config is not None and not config.command_enabled(BotCommand.HELP.value):
            return None
        prefix = config.prefix if config is not None else self._prefix
        return self._help_reply(config, prefix, channel_id, guild_id)

    def _embed_reply(self, *, guild_id, can_manage, args, prefix) -> Reply:
        if guild_id is None:
            return Reply("O comando de embed só funciona dentro de um servidor.")
        if not can_manage:
            return Reply(
                "Você não tem permissão para publicar embeds: é preciso "
                "poder gerenciar mensagens ou gerenciar o servidor.")
        try:
            spec = parse_embed_args(args)
        except EmbedCommandError as exc:
            return Reply(f"⚠️ {exc}")
        return Reply("", embed=spec.to_embed_dict())

    def handle_embed_command(
        self, *, guild_id: int | None, can_manage: bool, spec_kwargs: dict,
    ) -> Reply | None:
        """``/embed`` (slash): mesma regra do ``!embed``.

        None = comando desligado neste servidor (silêncio, como no prefixo).
        """
        config = self._guild_config(guild_id)
        if config is not None and not config.command_enabled(BotCommand.EMBED.value):
            return None
        if guild_id is None:
            return Reply("O comando de embed só funciona dentro de um servidor.")
        if not can_manage:
            return Reply(
                "Você não tem permissão para publicar embeds: é preciso "
                "poder gerenciar mensagens ou gerenciar o servidor.")
        try:
            spec: EmbedSpec = build_embed_spec(**spec_kwargs)
        except EmbedCommandError as exc:
            return Reply(f"⚠️ {exc}")
        return Reply("", embed=spec.to_embed_dict())
    def check_automod(
        self, message: IncomingMessage, *, author_id: int | None = None,
        author_name: str = "",
    ) -> AutomodDecision | None:
        """Automod básico: decide se a mensagem é barrada neste servidor.

        Com decisão, registra o caso (``automod_block``) para o histórico
        do módulo Moderação; quem apaga/avisa é o adaptador do Gateway.
        Bots e DM nunca são barrados.
        """
        if message.author_is_bot or message.guild_id is None:
            return None
        if self._module_configs is None:
            return None
        config = self._module_configs.get(f"{message.guild_id}:moderacao")
        decision = evaluate_automod(config, message.content)
        if decision is None:
            return None
        if self._moderation_cases is not None:
            self._moderation_cases.save(ModerationCase(
                id=new_case_id(), guild_id=str(message.guild_id),
                action="automod_block",
                target_user_id=str(author_id) if author_id else None,
                target_name=author_name, reason=decision.reason,
                actor_name="Sophia (automod)",
            ))
        return decision

    def handle_button(
        self,
        custom_id: str | None,
        current_role_ids: Iterable[int],
        guild_id: int | None = None,
    ) -> RoleToggleResult | None:
        """Toggle de button role; None se o botão não é de cargo.

        Levanta UnknownCustomIdError se o botão não tem cargo associado —
        o adaptador traduz isso numa resposta efêmera amigável. Servidor com
        button roles desligados: silêncio (None).
        """
        if self._role_service is None or not is_button_role_custom_id(custom_id):
            return None
        config = self._guild_config(guild_id)
        if config is not None and not config.button_roles_enabled:
            return None
        return self._role_service.toggle(custom_id or "", current_role_ids, guild_id=guild_id)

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
        """Cargo por reação; None se não é painel nosso ou está desligado."""
        if self._reaction_service is None or author_is_bot:
            return None
        config = self._guild_config(guild_id)
        if config is not None and not config.reaction_roles_enabled:
            return None
        return self._reaction_service.handle_reaction(
            guild_id=guild_id,
            channel_id=channel_id,
            message_id=message_id,
            emoji=emoji,
            added=added,
            author_is_bot=author_is_bot,
            current_role_ids=current_role_ids,
        )

    def handle_member_event(self, event: MemberEvent) -> MemberEventMessage | None:
        """Membro entrou/saiu: embed para o canal configurado, ou silêncio.

        Sem config por servidor não há canal definido, então nada é postado.
        A config é relida do JSON compartilhado a cada evento: o que o
        painel salva vale já para o bot online.
        """
        config = self._guild_config(event.guild_id, event.guild_name)
        if config is None:
            return None
        return build_member_event_message(config, event)

    def handle_guild_join(self, guild_id: int, guild_name: str = "") -> GuildConfig | None:
        """Sophia entrou num servidor: cria a config com padrões seguros."""
        if self._guild_service is None:
            return None
        return self._guild_service.on_guild_join(guild_id, guild_name)

    def handle_guild_remove(self, guild_id: int) -> GuildConfig | None:
        """Sophia saiu de um servidor: marca a config inativa (não apaga)."""
        if self._guild_service is None:
            return None
        return self._guild_service.on_guild_remove(guild_id)

    def sync_known_guilds(self, guilds: Iterable[tuple[int, str]]) -> int:
        """Garante config para cada servidor já conhecido (ex.: no on_ready).

        Devolve quantos servidores foram sincronizados. Idempotente: não
        sobrescreve preferências existentes.
        """
        if self._guild_service is None:
            return 0
        count = 0
        for guild_id, guild_name in guilds:
            self._guild_service.get_or_create(guild_id, guild_name)
            count += 1
        return count
