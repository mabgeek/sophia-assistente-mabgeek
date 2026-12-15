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
from ..bot.roles import RoleBinding, RoleBindingRepository
from ..client import DiscordClient
from ..sso.domain import UserGuild
from ..sso.oauth import DiscordOAuthClient
from .config import PanelConfig
from .domain import PanelGuild, PanelValidationError, binding_to_dict

_CACHE_TTL_SECONDS = 30


class PanelForbiddenError(RuntimeError):
    """Usuário sem permissão neste servidor, ou Sophia ausente (HTTP 403)."""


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
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._config = config
        self._oauth = oauth_client
        self._bot = bot_client
        self._guilds = guild_service
        self._roles = role_repository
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
