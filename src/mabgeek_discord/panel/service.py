"""Serviço do painel: autorização por servidor e edição das configurações.

Regra central: o usuário só vê/edita servidores onde ele é dono ou tem
*Administrador*/*Gerenciar servidor* (escopo OAuth2 ``guilds``) **e** onde a
Sophia está presente (cruzamento com os servidores do bot, somente leitura).
Servidores administráveis sem a Sophia aparecem só com o link de convite.
"""

from __future__ import annotations

import time
from collections.abc import Callable

from ..bot.guilds import GuildConfig, GuildConfigService
from ..bot.invite import create_invite_link
from ..bot.reaction_roles import (
    InMemoryReactionRoleRepository,
    ReactionRolePanel,
    ReactionRoleRepository,
    with_message,
)
from ..bot.roles import RoleBinding, RoleBindingRepository
from ..client import DiscordClient
from ..sso.domain import UserGuild
from ..sso.oauth import DiscordOAuthClient
from .config import PanelConfig
from .domain import PanelGuild, PanelValidationError, binding_to_dict

_CACHE_TTL_SECONDS = 30


class PanelForbiddenError(RuntimeError):
    """Usuário sem permissão neste servidor, ou Sophia ausente (HTTP 403)."""


class PanelNotFoundError(RuntimeError):
    """Recurso do painel não encontrado neste servidor (HTTP 404)."""


class PanelService:
    """Casos de uso do painel, sem conhecer HTTP (Ports & Adapters)."""

    def __init__(
        self,
        config: PanelConfig,
        *,
        oauth_client: DiscordOAuthClient,
        bot_client: DiscordClient,
        guild_service: GuildConfigService,
        role_repository: RoleBindingRepository,
        reaction_repository: ReactionRoleRepository | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._config = config
        self._oauth = oauth_client
        self._bot = bot_client
        self._guilds = guild_service
        self._roles = role_repository
        self._reactions = reaction_repository or InMemoryReactionRoleRepository()
        self._clock = clock
        self._bot_guilds_cache: tuple[float, set[int]] | None = None
        self._user_guilds_cache: dict[str, tuple[float, list[UserGuild]]] = {}

    # --- convite -----------------------------------------------------------
    def invite_url(self) -> str:
        """Link público para adicionar a Sophia a outro servidor (sem segredo)."""
        return create_invite_link(self._config.sso.client_id).url

    # --- leitura -----------------------------------------------------------
    def _bot_guild_ids(self) -> set[int]:
        now = self._clock()
        if self._bot_guilds_cache and now - self._bot_guilds_cache[0] < _CACHE_TTL_SECONDS:
            return self._bot_guilds_cache[1]
        ids = {int(guild.id) for guild in self._bot.list_guilds()}
        self._bot_guilds_cache = (now, ids)
        return ids

    def _manageable_guilds(self, access_token: str) -> list[UserGuild]:
        now = self._clock()
        cached = self._user_guilds_cache.get(access_token)
        if cached and now - cached[0] < _CACHE_TTL_SECONDS:
            return cached[1]
        guilds = [g for g in self._oauth.current_user_guilds(access_token) if g.can_manage]
        guilds.sort(key=lambda g: g.name.lower())
        self._user_guilds_cache[access_token] = (now, guilds)
        return guilds

    def list_guilds(self, access_token: str) -> list[PanelGuild]:
        """Servidores administráveis do usuário, marcando onde a Sophia está."""
        bot_ids = self._bot_guild_ids()
        result: list[PanelGuild] = []
        for guild in self._manageable_guilds(access_token):
            present = int(guild.id) in bot_ids
            config = self._guilds.get_or_create(int(guild.id), guild.name) if present else None
            result.append(PanelGuild(guild=guild, sophia_present=present, config=config))
        # Com a Sophia primeiro (são os configuráveis), depois os demais.
        result.sort(key=lambda item: (not item.sophia_present, item.guild.name.lower()))
        return result

    def _authorize(self, access_token: str, guild_id: int) -> UserGuild:
        """Servidor administrável pelo usuário E com a Sophia; senão 403."""
        for guild in self._manageable_guilds(access_token):
            if int(guild.id) == guild_id:
                if guild_id not in self._bot_guild_ids():
                    raise PanelForbiddenError(
                        "A Sophia ainda não está neste servidor. "
                        "Adicione-a pelo link de convite e tente de novo."
                    )
                return guild
        raise PanelForbiddenError(
            "Você não tem permissão de administrador/gerenciar servidor "
            "neste servidor, ou ele não está na sua conta do Discord."
        )

    def get_guild(self, access_token: str, guild_id: int) -> dict[str, object]:
        guild = self._authorize(access_token, guild_id)
        config = self._guilds.get_or_create(guild_id, guild.name)
        return {
            "guild": PanelGuild(guild=guild, sophia_present=True, config=config).to_dict(),
            "config": config.to_dict(),
            "button_role_bindings": [
                binding_to_dict(b) for b in self._bindings_for(guild_id)
            ],
            "reaction_role_panels": [
                panel.to_dict()
                for panel in self._reactions.list_for_guild(guild_id)
            ],
            # Presença é global do bot (uma só no Discord), não por servidor.
            "presence": self._config.presence,
        }

    def _bindings_for(self, guild_id: int) -> list[RoleBinding]:
        return [
            b for b in self._roles.list_all() if b.guild_id in (None, guild_id)
        ]

    # --- escrita -----------------------------------------------------------
    def update_config(
        self, access_token: str, guild_id: int, changes: dict[str, object]
    ) -> GuildConfig:
        guild = self._authorize(access_token, guild_id)
        return self._guilds.update(guild_id, guild.name, **changes)

    def replace_bindings(
        self, access_token: str, guild_id: int, bindings: list[RoleBinding]
    ) -> list[RoleBinding]:
        """Substitui os botões de cargo deste servidor (sem tocar nos demais)."""
        self._authorize(access_token, guild_id)
        existing = self._roles.list_all()
        mine = {b.custom_id for b in existing if b.guild_id in (None, guild_id)}
        others = {b.custom_id: b for b in existing if b.guild_id not in (None, guild_id)}
        for binding in bindings:
            conflict = others.get(binding.custom_id)
            if conflict is not None:
                raise PanelValidationError(
                    f"O botão {binding.custom_id} já é usado em outro servidor; "
                    "escolha outro slug."
                )
        keep = {b.custom_id for b in bindings}
        for custom_id in mine - keep:
            self._roles.delete(custom_id)
        for binding in bindings:
            self._roles.save(binding)
        return self._bindings_for(guild_id)


    # --- canais/cargos para a GUI (somente leitura, via bot) ---------------
    def list_channels(self, access_token: str, guild_id: int) -> list[dict]:
        """Canais de texto/anúncios onde um painel pode ser publicado."""
        self._authorize(access_token, guild_id)
        channels = [
            c for c in self._bot.list_channels(str(guild_id)) if c.type in (0, 5)
        ]
        channels.sort(key=lambda c: c.name.lower())
        return [
            {"id": c.id, "name": c.name, "type": c.type} for c in channels
        ]

    def list_roles(self, access_token: str, guild_id: int) -> list[dict]:
        """Cargos do servidor para escolher nos pares (sem @everyone)."""
        self._authorize(access_token, guild_id)
        return [
            {
                "id": role.id,
                "name": role.name,
                "position": role.position,
                "color": role.color,
                "managed": role.managed,
            }
            for role in self._bot.list_roles(str(guild_id))
            if role.id != str(guild_id)  # @everyone tem o mesmo ID do servidor
        ]

    # --- cargos por reação ---------------------------------------------------
    def list_reaction_panels(
        self, access_token: str, guild_id: int
    ) -> list[ReactionRolePanel]:
        self._authorize(access_token, guild_id)
        return self._reactions.list_for_guild(guild_id)

    def _reaction_panel(self, guild_id: int, panel_id: str) -> ReactionRolePanel:
        panel = self._reactions.get(panel_id)
        if panel is None or panel.guild_id != guild_id:
            raise PanelNotFoundError("Painel de cargos por reação não encontrado.")
        return panel

    def create_reaction_panel(
        self, access_token: str, guild_id: int, panel: ReactionRolePanel
    ) -> ReactionRolePanel:
        self._authorize(access_token, guild_id)
        self._reactions.save(panel)
        return panel

    def update_reaction_panel(
        self, access_token: str, guild_id: int, panel: ReactionRolePanel
    ) -> ReactionRolePanel:
        self._authorize(access_token, guild_id)
        self._reaction_panel(guild_id, panel.id)  # 404 se não é deste servidor
        self._reactions.save(panel)
        return panel

    def delete_reaction_panel(
        self, access_token: str, guild_id: int, panel_id: str
    ) -> None:
        self._authorize(access_token, guild_id)
        self._reaction_panel(guild_id, panel_id)
        self._reactions.delete(panel_id)

    def publish_reaction_panel(
        self, access_token: str, guild_id: int, panel_id: str
    ) -> ReactionRolePanel:
        """Publica (ou republica as reações) usando o token do bot no back-end.

        Sem ``message_id``: posta um embed novo no canal escolhido e guarda
        o ID. Com ``message_id``: valida a mensagem existente. Nos dois
        casos adiciona as reações dos pares, na ordem. Erros do Discord
        sobem como DiscordAPIError (a camada HTTP traduz para 502).
        """
        self._authorize(access_token, guild_id)
        panel = self._reaction_panel(guild_id, panel_id)
        if panel.message_id is None:
            message = self._bot.create_message(
                str(panel.channel_id), embeds=[panel.embed_dict()]
            )
            panel = with_message(panel, int(message.id))
            self._reactions.save(panel)
        else:
            self._bot.get_message(str(panel.channel_id), str(panel.message_id))
        for pair in panel.pairs:
            self._bot.add_reaction(
                str(panel.channel_id),
                str(panel.message_id),
                pair.emoji.api_value,
            )
        return panel
