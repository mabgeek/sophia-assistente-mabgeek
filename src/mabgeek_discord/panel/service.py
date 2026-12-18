"""Serviço do painel: autorização por servidor e edição das configurações.

Regra central: o usuário só vê/edita servidores onde ele é dono ou tem
*Administrador*/*Gerenciar servidor* (escopo OAuth2 ``guilds``) **e** onde a
Sophia está presente (cruzamento com os servidores do bot, somente leitura).
Servidores administráveis sem a Sophia aparecem só com o link de convite.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from ..bot.admin_users import (
    _DUMMY_HASH,
    AdminUser,
    AdminUserError,
    AdminUserRepository,
    InMemoryAdminUserRepository,
    hash_password,
    validate_profile,
    validate_username,
    verify_password,
)
from ..bot.audit import AuditEvent, AuditEventRepository, InMemoryAuditEventRepository
from ..bot.commands import COMMANDS_BY_ID, command_catalog_payload
from ..bot.guild_modules import (
    ANNOUNCEMENT_STATUSES,
    GUILD_MODULE_IDS,
    TICKET_PRIORITIES,
    TICKET_STATUSES,
    Announcement,
    GuildModuleConfig,
    InMemoryAnnouncementRepository,
    InMemoryGuildModuleConfigRepository,
    InMemoryModerationCaseRepository,
    InMemorySupportTicketRepository,
    ModerationCase,
    ModuleValidationError,
    SupportTicket,
    default_module_config,
    new_announcement_id,
    new_case_id,
    new_ticket_id,
    validate_settings,
)
from ..bot.guilds import GuildConfig, GuildConfigService
from ..bot.invite import create_invite_link
from ..bot.reaction_roles import (
    InMemoryReactionRoleRepository,
    ReactionRolePanel,
    ReactionRoleRepository,
    with_message,
)
from ..bot.registry import (
    Feature,
    InMemoryFeatureRepository,
    InMemoryPanelStateRepository,
    InMemoryPermissionRepository,
    InMemoryProfileRepository,
    Permission,
    Profile,
    UserPanelStateRecord,
    now_iso,
    seed_rbac,
)
from ..bot.roles import RoleBinding, RoleBindingRepository
from ..client import DiscordAPIError, DiscordClient
from ..sso.domain import UserGuild
from ..sso.oauth import DiscordOAuthClient
from .config import PanelConfig
from .domain import PanelGuild, PanelValidationError, binding_to_dict
from .frontend import (
    FRONTEND_MODULES,
    MODULES_BY_ID,
    PERSISTENCE_POLICY,
    PLAN_CATALOG,
    SUPPORTED_LOCALES,
    SUPPORTED_THEMES,
    breadcrumb,
    module_payload,
)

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
        audit_repository: AuditEventRepository | None = None,
        admin_user_repository: AdminUserRepository | None = None,
        profile_repository=None,
        permission_repository=None,
        feature_repository=None,
        state_repository=None,
        module_config_repository=None,
        support_ticket_repository=None,
        announcement_repository=None,
        moderation_case_repository=None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._config = config
        self._oauth = oauth_client
        self._bot = bot_client
        self._guilds = guild_service
        self._roles = role_repository
        self._reactions = reaction_repository or InMemoryReactionRoleRepository()
        self._audit = audit_repository or InMemoryAuditEventRepository()
        self._admin_users = admin_user_repository or InMemoryAdminUserRepository()
        # RBAC persistido (docs/data-model.md): perfil -> permissões ->
        # funcionalidades. Catálogo padrão semeado só com os três vazios,
        # para exclusões feitas na tela não voltarem a cada reinício.
        self._profiles = profile_repository or InMemoryProfileRepository()
        self._permissions = permission_repository or InMemoryPermissionRepository()
        self._features = feature_repository or InMemoryFeatureRepository()
        if not (self._profiles.list_all() or self._permissions.list_all()
                or self._features.list_all()):
            seed_rbac(self._features, self._permissions, self._profiles)
        # Estado do usuário (servidor/módulo/breadcrumb/tema/idioma),
        # separado da sessão: sobrevive a expiração/logout/reinício.
        self._states = state_repository or InMemoryPanelStateRepository()
        # Módulos por servidor (moderação/suporte/conteúdo/voz), mesmo
        # backend dos demais cadastros (JSON/MongoDB/relacional).
        self._module_configs = (
            module_config_repository or InMemoryGuildModuleConfigRepository()
        )
        self._tickets = support_ticket_repository or InMemorySupportTicketRepository()
        self._announcements = (
            announcement_repository or InMemoryAnnouncementRepository()
        )
        self._moderation_cases = (
            moderation_case_repository or InMemoryModerationCaseRepository()
        )
        self._login_failures: dict[str, list[float]] = {}
        self._clock = clock
        self._bot_guilds_cache: tuple[float, set[int]] | None = None
        self._user_guilds_cache: dict[str, tuple[float, list[UserGuild]]] = {}

    # --- convite -----------------------------------------------------------
    def invite_url(self) -> str:
        """Link público para adicionar a Sophia a outro servidor (sem segredo)."""
        return create_invite_link(self._config.sso.client_id).url

    def public_invite_url(self) -> str | None:
        """Convite público fail-closed: sem Client ID válido, nenhum link.

        O CTA da página principal convida a Sophia Bot sem exigir login no
        portal; a URL só carrega o Client ID público, escopos
        ``bot applications.commands`` e permissões completas
        (Administrator — permitir tudo, autorizado pela Rebeca). Placeholder/inválido devolve ``None`` para o front
        não mandar o usuário a um formulário inválido do Discord.
        """
        try:
            return self.invite_url()
        except ValueError:
            return None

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

    def get_guild(
        self, access_token: str, guild_id: int, *, user_id: str | None = None
    ) -> dict[str, object]:
        guild = self._authorize(access_token, guild_id)
        config = self._guilds.get_or_create(guild_id, guild.name)
        state = (
            self._record_navigation(user_id, guild=guild, module_id=None)
            if user_id else None
        )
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
            "breadcrumb": breadcrumb(guild_id=guild_id, guild_name=guild.name),
            "state": state,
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

    # --- comandos do bot por servidor (toggle da tela de comandos) -----
    def list_commands(self, access_token: str, guild_id: int) -> dict[str, object]:
        """Catálogo real + estado ligado/desligado neste ``guild_id``."""
        guild = self._authorize(access_token, guild_id)
        config = self._guilds.get_or_create(guild_id, guild.name)
        return {
            "guild_id": str(guild_id),
            **command_catalog_payload(
                disabled_commands=config.disabled_commands,
                prefix=config.prefix,
                commands_enabled=config.commands_enabled,
            ),
        }

    def update_command_toggle(
        self, access_token: str, guild_id: int, payload: object,
    ) -> dict[str, object]:
        """Liga/desliga comando(s) neste servidor; devolve o catálogo novo.

        Aceita ``{"command": "embed", "enabled": false}`` (um toggle, como
        a tela da Rebeca) ou ``{"disabled_commands": ["embed"]}`` (lista
        completa). Persistido na config do servidor — o bot relê e
        respeita na execução, sem estado local no front.
        """
        guild = self._authorize(access_token, guild_id)
        if not isinstance(payload, dict) or not payload:
            raise PanelValidationError(
                'Envie {"command": "...", "enabled": true|false} ou '
                '{"disabled_commands": [...]}.')
        config = self._guilds.get_or_create(guild_id, guild.name)
        if "disabled_commands" in payload:
            disabled = payload["disabled_commands"]
        elif "command" in payload:
            command = payload.get("command")
            enabled = payload.get("enabled")
            if command not in COMMANDS_BY_ID:
                raise PanelValidationError(f"Comando desconhecido: {command!r}.")
            if not isinstance(enabled, bool):
                raise PanelValidationError("enabled deve ser true ou false.")
            current = set(config.disabled_commands)
            if enabled:
                current.discard(command)
            else:
                current.add(command)
            disabled = sorted(current)
        else:
            raise PanelValidationError(
                'Envie {"command": "...", "enabled": true|false} ou '
                '{"disabled_commands": [...]}.')
        try:
            updated = self._guilds.update(
                guild_id, guild.name, disabled_commands=disabled)
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
        return {
            "guild_id": str(guild_id),
            **command_catalog_payload(
                disabled_commands=updated.disabled_commands,
                prefix=updated.prefix,
                commands_enabled=updated.commands_enabled,
            ),
        }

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



    # --- estado do usuário (persistido, independente da sessão) ----------
    def _now_iso(self) -> str:
        return datetime.fromtimestamp(self._clock(), UTC).isoformat().replace(
            "+00:00", "Z"
        )

    def _state_record(self, user_id: str) -> UserPanelStateRecord:
        record = self._states.get(str(user_id))
        if record is None:
            record = UserPanelStateRecord(
                user_id=str(user_id),
                breadcrumb=tuple(breadcrumb()),
                created_at=self._now_iso(),
                updated_at=self._now_iso(),
            )
            self._states.save(record)
        return record

    def _state_payload(
        self, record: UserPanelStateRecord, *, guild_name: str = "",
        selected_guild_available: bool | None = None,
    ) -> dict[str, object]:
        module = MODULES_BY_ID.get(record.current_module_id or "")
        if record.selected_guild_id and selected_guild_available is not False:
            trail = breadcrumb(
                guild_id=record.selected_guild_id,
                guild_name=guild_name,
                module=module,
            )
        elif record.breadcrumb and selected_guild_available is None:
            trail = [dict(item) for item in record.breadcrumb]
        else:
            # Servidor guardado indisponível agora: mantém a seleção salva,
            # mas não expõe nome/trilha de servidor sem acesso atual.
            trail = breadcrumb()
        return {
            "selected_guild_id": record.selected_guild_id,
            "favorite_guild_ids": list(record.favorite_guild_ids),
            "selected_guild_available": selected_guild_available,
            "current_module_id": record.current_module_id,
            "theme": record.theme,
            "locale": record.locale,
            "breadcrumb": trail,
            "preferences": {"theme": record.theme, "locale": record.locale},
            "persistence": dict(PERSISTENCE_POLICY),
            "updated_at": record.updated_at,
        }

    def _save_state(
        self, record: UserPanelStateRecord, *, guild_name: str = ""
    ) -> dict[str, object]:
        module = MODULES_BY_ID.get(record.current_module_id or "")
        trail = breadcrumb(
            guild_id=record.selected_guild_id,
            guild_name=guild_name,
            module=module if record.selected_guild_id else None,
        )
        saved = replace(
            record, breadcrumb=tuple(trail), updated_at=self._now_iso()
        )
        self._states.save(saved)
        return self._state_payload(
            saved, guild_name=guild_name, selected_guild_available=True
            if saved.selected_guild_id else None,
        )

    def _record_navigation(
        self, user_id: str, *, guild: UserGuild, module_id: str | None
    ) -> dict[str, object]:
        record = self._state_record(user_id)
        return self._save_state(
            replace(
                record,
                selected_guild_id=str(guild.id),
                current_module_id=module_id,
            ),
            guild_name=guild.name,
        )

    def ensure_frontend_state(self, user_id: str) -> dict[str, object]:
        """Cria o estado padrão no primeiro login (sem listar servidores)."""
        return self._state_payload(self._state_record(user_id))

    def frontend_state(
        self, access_token: str, user_id: str
    ) -> dict[str, object]:
        """Estado restaurável do usuário, conferido contra o RBAC atual."""
        record = self._state_record(user_id)
        if not record.selected_guild_id:
            return self._state_payload(record)
        guild_id = int(record.selected_guild_id)
        for panel_guild in self.list_guilds(access_token):
            if int(panel_guild.guild.id) == guild_id and panel_guild.sophia_present:
                return self._state_payload(
                    record, guild_name=panel_guild.guild.name,
                    selected_guild_available=True,
                )
        return self._state_payload(record, selected_guild_available=False)

    def update_frontend_state(
        self, access_token: str, user_id: str, payload: object
    ) -> dict[str, object]:
        """Atualiza servidor/favoritos/módulo/tema/idioma e regera o breadcrumb.

        O breadcrumb é sempre gerado no servidor (o front só renderiza);
        servidor selecionado precisa passar no RBAC por ``guild_id``.
        """
        if not isinstance(payload, dict) or not payload:
            raise PanelValidationError("Estado deve ser um objeto JSON não vazio.")
        allowed = {"selected_guild_id", "favorite_guild_ids",
                   "current_module_id", "theme", "locale"}
        unknown = sorted(set(payload) - allowed)
        if unknown:
            raise PanelValidationError(
                "Campos de estado desconhecidos: " + ", ".join(unknown)
            )
        record = self._state_record(user_id)
        selected = record.selected_guild_id
        favorites = record.favorite_guild_ids
        module_id = record.current_module_id
        theme = record.theme
        locale = record.locale
        guild_name = ""
        if "selected_guild_id" in payload:
            raw = payload["selected_guild_id"]
            if raw is None:
                selected, module_id = None, None
            elif isinstance(raw, (str, int)) and str(raw).isdigit():
                guild = self._authorize(access_token, int(raw))
                selected, guild_name = str(guild.id), guild.name
                if selected != record.selected_guild_id:
                    module_id = None
            else:
                raise PanelValidationError("selected_guild_id deve ser snowflake ou null.")
        if "favorite_guild_ids" in payload:
            raw_favorites = payload["favorite_guild_ids"]
            if not isinstance(raw_favorites, list) or len(raw_favorites) > 100:
                raise PanelValidationError(
                    "favorite_guild_ids deve ser lista de até 100 snowflakes."
                )
            parsed: list[str] = []
            for item in raw_favorites:
                if not isinstance(item, (str, int)) or isinstance(item, bool) \
                        or not str(item).isdigit():
                    raise PanelValidationError(
                        "favorite_guild_ids deve conter só snowflakes."
                    )
                if str(item) not in parsed:
                    parsed.append(str(item))
            # Favorito só de servidor que o usuário administra (RBAC atual);
            # a Sophia pode ainda não estar nele (fluxo de convite).
            administrable = {
                str(panel_guild.guild.id)
                for panel_guild in self.list_guilds(access_token)
            }
            if any(guild_id not in administrable for guild_id in parsed):
                raise PanelForbiddenError(
                    "favorite_guild_ids contém servidor fora do seu acesso."
                )
            favorites = tuple(parsed)
        if "current_module_id" in payload:
            raw_module = payload["current_module_id"]
            if raw_module is None:
                module_id = None
            elif isinstance(raw_module, str) and raw_module in MODULES_BY_ID:
                module_id = raw_module
            else:
                raise PanelValidationError("current_module_id não é um módulo do painel.")
        if module_id and not selected:
            raise PanelValidationError(
                "current_module_id exige um servidor selecionado."
            )
        if selected and not guild_name:
            try:
                guild_name = self._authorize(access_token, int(selected)).name
            except PanelForbiddenError:
                guild_name = ""
        if "theme" in payload:
            if payload["theme"] not in SUPPORTED_THEMES:
                raise PanelValidationError(
                    "theme deve ser system, light ou dark."
                )
            theme = str(payload["theme"])
        if "locale" in payload:
            if payload["locale"] not in SUPPORTED_LOCALES:
                raise PanelValidationError(
                    "locale deve ser um de: " + ", ".join(SUPPORTED_LOCALES)
                )
            locale = str(payload["locale"])
        updated = replace(
            record,
            selected_guild_id=selected,
            favorite_guild_ids=favorites,
            current_module_id=module_id,
            theme=theme,
            locale=locale,
        )
        if selected and not guild_name:
            # Preferência salva sem apagar a seleção indisponível.
            saved = replace(
                updated, breadcrumb=tuple(breadcrumb()),
                updated_at=self._now_iso(),
            )
            self._states.save(saved)
            return self._state_payload(saved, selected_guild_available=False)
        return self._save_state(updated, guild_name=guild_name)

    # --- contrato do front-end (PR nº 31, por guild_id) -------------------
    def auth_payload(self) -> dict[str, object]:
        """Contrato de auth do front, sem segredo (0.8.4 fail-closed)."""
        return {
            "configured": self._config.sso.configured,
            "login_url": "/auth/discord/login",
            "logout_url": "/auth/logout",
            "scopes": list(self._config.sso.scopes),
            "csrf_header": "X-CSRF-Token",
            "sessions_url": "/api/frontend/sessions",
            "revoke_session_url_template": "/api/frontend/sessions/{id}",
            "revoke_all_sessions_url": "/api/frontend/sessions/revoke-all",
            "state_url": "/api/frontend/state",
            "bootstrap_url": "/api/frontend/bootstrap",
            "invite_url": self.public_invite_url(),
        }

    def frontend_bootstrap(
        self, access_token: str, *, user_id: str | None = None
    ) -> dict[str, object]:
        """Primeira chamada do front: guilds, módulos, breadcrumb e estado."""
        guilds = self.list_guilds(access_token)
        state = self.frontend_state(access_token, user_id) if user_id else None
        return {
            "demo": False,
            "auth": self.auth_payload(),
            "guilds": [g.to_dict() for g in guilds],
            "invite_url": self.invite_url(),
            "modules": [m.to_dict() for m in FRONTEND_MODULES],
            "breadcrumb": state["breadcrumb"] if state else breadcrumb(),
            "state": state,
            "preferences": state["preferences"] if state else {
                "theme": "system", "locale": "pt-BR"
            },
            "persistence": dict(PERSISTENCE_POLICY),
        }

    def frontend_module(
        self, access_token: str, guild_id: int, module_id: str,
        *, user: dict | None = None, user_id: str | None = None,
    ) -> dict[str, object]:
        """Dados reais de um módulo neste guild (RBAC do painel).

        Módulo ainda sem back-end devolve ``data: null`` com o motivo —
        nunca métrica fictícia como se fosse real.
        """
        module = MODULES_BY_ID.get(module_id)
        if module is None:
            raise PanelNotFoundError("Módulo do painel não encontrado.")
        guild = self._authorize(access_token, guild_id)
        config = self._guilds.get_or_create(guild_id, guild.name)
        state = (
            self._record_navigation(user_id, guild=guild, module_id=module.id)
            if user_id else None
        )
        if module.status != "implemented":
            data: object = None
            if module.id == "plano":
                data = {"subscription": None,
                        "catalog": [dict(plan) for plan in PLAN_CATALOG]}
            return module_payload(
                module, guild_id=guild_id, data=data,
                reason="Módulo ainda sem back-end; nenhum dado real a exibir.",
                guild_name=guild.name, state=state,
            )
        if module.id == "visao-geral":
            data = {
                "guild": PanelGuild(guild=guild, sophia_present=True,
                                    config=config).to_dict(),
                "config": config.to_dict(),
                "reaction_role_panels_total": len(
                    self._reactions.list_for_guild(guild_id)),
                "button_role_bindings_total": len(self._bindings_for(guild_id)),
                "commands_endpoint": f"/api/guilds/{guild_id}/commands",
                "disabled_commands": list(config.disabled_commands),
            }
        elif module.id == "comunidade":
            data = {
                "reaction_roles_enabled": config.reaction_roles_enabled,
                "button_roles_enabled": config.button_roles_enabled,
                "reaction_role_panels": [
                    panel.to_dict()
                    for panel in self._reactions.list_for_guild(guild_id)
                ],
                "button_role_bindings": [
                    binding_to_dict(b) for b in self._bindings_for(guild_id)
                ],
                "channels_endpoint": f"/api/guilds/{guild_id}/channels",
                "roles_endpoint": f"/api/guilds/{guild_id}/roles",
                "reaction_roles_endpoint": (
                    f"/api/guilds/{guild_id}/reaction-roles"),
            }
        elif module.id == "seguranca":
            data = {
                "access": "owner_or_administrator_or_manage_guild",
                "sophia_present": True,
                "csrf_required_for_writes": True,
                "config_endpoint": f"/api/guilds/{guild_id}/config",
            }
        elif module.id == "engajamento":
            cfg = config.to_dict()
            data = {key: cfg[key] for key in (
                "welcome_enabled", "welcome_channel_id", "welcome_title",
                "welcome_description", "welcome_color", "welcome_image_url",
                "farewell_enabled", "farewell_channel_id", "farewell_title",
                "farewell_description", "farewell_color",
                "farewell_image_url",
            )}
            data["config_endpoint"] = f"/api/guilds/{guild_id}/config"
        elif module.id in GUILD_MODULE_IDS:
            data = self._module_data(guild_id, module.id)
        elif module.id == "registros":
            data = {"events": [
                event.to_dict() for event in self._audit.list_recent(
                    limit=50, guild_id=guild_id)
            ]}
        else:  # conta
            data = {"user": user, "guild_id": str(guild_id),
                    "guild_name": guild.name}
        return module_payload(
            module, guild_id=guild_id, data=data,
            guild_name=guild.name, state=state,
        )



    # --- módulos por servidor: moderação/suporte/conteúdo/voz -------------
    # Configuração persistida por guild_id + fila de tickets, anúncios
    # (rascunho/agendado/aprovado/publicado) e casos de moderação. Voz é
    # configuração nesta etapa (criação automática de canais é a seguinte)
    # e o payload diz isso em ``capabilities``, sem fingir execução.
    def _module_config(self, guild_id: int, module_id: str) -> GuildModuleConfig:
        stored = self._module_configs.get(f"{guild_id}:{module_id}")
        return stored or default_module_config(guild_id, module_id)

    def _for_guild(self, repository, guild_id: int) -> list:
        items = [
            item for item in repository.list_all()
            if str(item.guild_id) == str(guild_id)
        ]
        return sorted(items, key=lambda item: item.created_at, reverse=True)

    def _module_data(self, guild_id: int, module_id: str) -> dict[str, object]:
        config = self._module_config(guild_id, module_id)
        base: dict[str, object] = {
            "config": {
                "enabled": config.enabled,
                "settings": dict(config.settings),
                "updated_by": config.updated_by,
                "updated_at": config.updated_at,
            },
            "config_endpoint": f"/api/guilds/{guild_id}/modules/{module_id}/config",
        }
        if module_id == "moderacao":
            cases = self._for_guild(self._moderation_cases, guild_id)
            base["cases"] = [case.to_dict() for case in cases[:50]]
            base["totals"] = {
                "cases": len(cases),
                "automod_blocks": sum(
                    1 for case in cases if case.action == "automod_block"
                ),
            }
            base["cases_endpoint"] = (
                f"/api/guilds/{guild_id}/modules/moderacao/cases"
            )
            base["capabilities"] = {
                "automod": "bot_gateway",
                "manual_actions": ["warn", "note", "timeout", "kick", "ban"],
            }
        elif module_id == "suporte":
            tickets = self._for_guild(self._tickets, guild_id)
            base["tickets"] = [ticket.to_dict() for ticket in tickets[:100]]
            base["totals"] = {
                status: sum(1 for t in tickets if t.status == status)
                for status in TICKET_STATUSES
            }
            base["tickets_endpoint"] = (
                f"/api/guilds/{guild_id}/modules/suporte/tickets"
            )
        elif module_id == "conteudo":
            announcements = self._for_guild(self._announcements, guild_id)
            base["announcements"] = [
                item.to_dict() for item in announcements[:100]
            ]
            base["totals"] = {
                status: sum(1 for a in announcements if a.status == status)
                for status in ANNOUNCEMENT_STATUSES
            }
            base["announcements_endpoint"] = (
                f"/api/guilds/{guild_id}/modules/conteudo/announcements"
            )
            base["capabilities"] = {
                "publish": "manual_or_approved",
                "scheduled_execution": "persisted_draft",
            }
        else:  # voz
            base["capabilities"] = {"temporary_channels": "config_only"}
        return base

    @staticmethod
    def _payload_dict(payload: object) -> dict:
        if not isinstance(payload, dict) or not payload:
            raise PanelValidationError("Envie um objeto JSON não vazio.")
        return payload

    @staticmethod
    def _check_unknown(payload: dict, allowed: set[str]) -> None:
        unknown = sorted(set(payload) - allowed)
        if unknown:
            raise PanelValidationError(
                "Campos desconhecidos: " + ", ".join(unknown)
            )

    def update_module_config(
        self, access_token: str, guild_id: int, module_id: str,
        payload: object, *, actor_id: str = "",
    ) -> dict[str, object]:
        """Liga/desliga e configura um módulo neste servidor (RBAC+CSRF)."""
        if module_id not in GUILD_MODULE_IDS:
            raise PanelNotFoundError("Módulo do painel não encontrado.")
        self._authorize(access_token, guild_id)
        data = self._payload_dict(payload)
        self._check_unknown(data, {"enabled", "settings"})
        current = self._module_config(guild_id, module_id)
        enabled = current.enabled
        if "enabled" in data:
            if not isinstance(data["enabled"], bool):
                raise PanelValidationError("enabled deve ser true ou false.")
            enabled = data["enabled"]
        settings = dict(current.settings)
        if "settings" in data:
            try:
                settings = validate_settings(
                    module_id, data["settings"], current=settings
                )
            except ModuleValidationError as exc:
                raise PanelValidationError(str(exc)) from exc
        saved = GuildModuleConfig(
            guild_id=str(guild_id), module_id=module_id, enabled=enabled,
            settings=settings, updated_by=str(actor_id),
            created_at=current.created_at, updated_at=self._now_iso(),
        )
        self._module_configs.save(saved)
        return self._module_data(guild_id, module_id)

    # suporte: fila de tickets do servidor
    def create_ticket(
        self, access_token: str, guild_id: int, payload: object,
        *, user: dict | None = None,
    ) -> dict[str, object]:
        self._authorize(access_token, guild_id)
        data = self._payload_dict(payload)
        self._check_unknown(
            data, {"subject", "description", "category", "priority"}
        )
        config = self._module_config(guild_id, "suporte")
        category = str(data.get("category") or "geral").strip()
        categories = config.settings.get("categories") or ["geral"]
        if category not in categories:
            raise PanelValidationError(
                "category deve ser uma das categorias do servidor: "
                + ", ".join(categories)
            )
        try:
            ticket = SupportTicket(
                id=new_ticket_id(), guild_id=str(guild_id),
                subject=str(data.get("subject") or "").strip(),
                description=str(data.get("description") or "").strip(),
                category=category,
                priority=str(data.get("priority") or "normal"),
                requester_user_id=str((user or {}).get("id") or ""),
                requester_name=str(
                    (user or {}).get("display_name")
                    or (user or {}).get("username") or ""
                ),
                created_at=self._now_iso(), updated_at=self._now_iso(),
            )
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
        self._tickets.save(ticket)
        return ticket.to_dict()

    def update_ticket(
        self, access_token: str, guild_id: int, ticket_id: str,
        payload: object,
    ) -> dict[str, object]:
        self._authorize(access_token, guild_id)
        ticket = self._tickets.get(ticket_id)
        if ticket is None or str(ticket.guild_id) != str(guild_id):
            raise PanelNotFoundError("Ticket não encontrado neste servidor.")
        data = self._payload_dict(payload)
        self._check_unknown(
            data, {"status", "priority", "category", "assigned_to_user_id"}
        )
        changes: dict[str, object] = {"updated_at": self._now_iso()}
        if "status" in data:
            if data["status"] not in TICKET_STATUSES:
                raise PanelValidationError(
                    "status deve ser um de: " + ", ".join(TICKET_STATUSES)
                )
            changes["status"] = data["status"]
        if "priority" in data:
            if data["priority"] not in TICKET_PRIORITIES:
                raise PanelValidationError(
                    "priority deve ser um de: " + ", ".join(TICKET_PRIORITIES)
                )
            changes["priority"] = data["priority"]
        if "category" in data:
            config = self._module_config(guild_id, "suporte")
            categories = config.settings.get("categories") or ["geral"]
            if data["category"] not in categories:
                raise PanelValidationError(
                    "category deve ser uma das categorias do servidor: "
                    + ", ".join(categories)
                )
            changes["category"] = data["category"]
        if "assigned_to_user_id" in data:
            raw = data["assigned_to_user_id"]
            if raw in (None, ""):
                changes["assigned_to_user_id"] = None
            elif str(raw).isdigit():
                changes["assigned_to_user_id"] = str(raw)
            else:
                raise PanelValidationError(
                    "assigned_to_user_id deve ser snowflake ou null."
                )
        try:
            updated = replace(ticket, **changes)
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
        self._tickets.save(updated)
        return updated.to_dict()

    # conteúdo: anúncios em rascunho/agendados, publicação pelo bot
    def _parse_scheduled_for(self, raw: object) -> str | None:
        if raw in (None, ""):
            return None
        try:
            parsed = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            raise PanelValidationError(
                "scheduled_for deve ser data/hora ISO-8601 (ex.: "
                "2027-01-10T15:00:00Z)."
            ) from None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        if parsed.timestamp() <= self._clock():
            raise PanelValidationError(
                "scheduled_for deve estar no futuro."
            )
        return parsed.astimezone(UTC).isoformat().replace("+00:00", "Z")

    def _announcement_fields(
        self, guild_id: int, data: dict, *, current: Announcement | None = None
    ) -> dict[str, object]:
        config = self._module_config(guild_id, "conteudo")
        fields: dict[str, object] = {}
        if current is None or "title" in data:
            fields["title"] = str(data.get("title") or "").strip()
        if current is None or "body" in data:
            fields["body"] = str(data.get("body") or "").strip()
        if "channel_id" in data or current is None:
            raw = data.get("channel_id")
            if raw in (None, ""):
                fields["channel_id"] = (
                    config.settings.get("default_channel_id")
                    if current is None else None
                )
            elif str(raw).isdigit():
                fields["channel_id"] = str(raw)
            else:
                raise PanelValidationError(
                    "channel_id deve ser o ID numérico do canal ou null."
                )
        if "scheduled_for" in data or current is None:
            fields["scheduled_for"] = self._parse_scheduled_for(
                data.get("scheduled_for")
            )
        if "status" in data or current is None:
            status = str(data.get("status") or (
                "scheduled" if fields.get("scheduled_for") else "draft"
            ))
            if status not in ("draft", "scheduled"):
                raise PanelValidationError(
                    "status inicial/editável deve ser draft ou scheduled; "
                    "aprovar/publicar têm endpoints próprios."
                )
            scheduled_for = fields.get(
                "scheduled_for",
                current.scheduled_for if current else None,
            )
            if status == "scheduled" and not scheduled_for:
                raise PanelValidationError(
                    "Anúncio agendado exige scheduled_for no futuro."
                )
            fields["status"] = status
        return fields

    def create_announcement(
        self, access_token: str, guild_id: int, payload: object,
        *, actor_id: str = "",
    ) -> dict[str, object]:
        self._authorize(access_token, guild_id)
        data = self._payload_dict(payload)
        self._check_unknown(
            data, {"title", "body", "channel_id", "scheduled_for", "status"}
        )
        try:
            announcement = Announcement(
                id=new_announcement_id(), guild_id=str(guild_id),
                created_by=str(actor_id),
                created_at=self._now_iso(), updated_at=self._now_iso(),
                **self._announcement_fields(guild_id, data),
            )
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
        self._announcements.save(announcement)
        return announcement.to_dict()

    def _get_announcement(self, guild_id: int, announcement_id: str) -> Announcement:
        announcement = self._announcements.get(announcement_id)
        if announcement is None or str(announcement.guild_id) != str(guild_id):
            raise PanelNotFoundError("Anúncio não encontrado neste servidor.")
        return announcement

    def update_announcement(
        self, access_token: str, guild_id: int, announcement_id: str,
        payload: object,
    ) -> dict[str, object]:
        self._authorize(access_token, guild_id)
        current = self._get_announcement(guild_id, announcement_id)
        if current.status == "published":
            raise PanelValidationError(
                "Anúncio já publicado não pode ser editado; crie outro."
            )
        data = self._payload_dict(payload)
        self._check_unknown(
            data, {"title", "body", "channel_id", "scheduled_for", "status"}
        )
        try:
            updated = replace(
                current, updated_at=self._now_iso(),
                **self._announcement_fields(guild_id, data, current=current),
            )
        except ValueError as exc:
            raise PanelValidationError(str(exc)) from exc
        self._announcements.save(updated)
        return updated.to_dict()

    def delete_announcement(
        self, access_token: str, guild_id: int, announcement_id: str
    ) -> None:
        self._authorize(access_token, guild_id)
        current = self._get_announcement(guild_id, announcement_id)
        if current.status == "published":
            raise PanelValidationError(
                "Anúncio já publicado não pode ser excluído pelo painel."
            )
        self._announcements.delete(announcement_id)

    def approve_announcement(
        self, access_token: str, guild_id: int, announcement_id: str
    ) -> dict[str, object]:
        self._authorize(access_token, guild_id)
        current = self._get_announcement(guild_id, announcement_id)
        if current.status not in ("draft", "scheduled"):
            raise PanelValidationError(
                f"Anúncio em {current.status} não pode ser aprovado."
            )
        updated = replace(
            current, status="approved", updated_at=self._now_iso()
        )
        self._announcements.save(updated)
        return updated.to_dict()

    def publish_announcement(
        self, access_token: str, guild_id: int, announcement_id: str
    ) -> dict[str, object]:
        """Publica agora, como a Sophia, no canal do anúncio/padrão."""
        self._authorize(access_token, guild_id)
        current = self._get_announcement(guild_id, announcement_id)
        if current.status == "published":
            raise PanelValidationError("Anúncio já publicado.")
        if current.status == "cancelled":
            raise PanelValidationError("Anúncio cancelado não pode ser publicado.")
        config = self._module_config(guild_id, "conteudo")
        if config.settings.get("require_approval") \
                and current.status != "approved":
            raise PanelValidationError(
                "Este servidor exige aprovação antes de publicar o anúncio."
            )
        channel_id = current.channel_id or config.settings.get(
            "default_channel_id"
        )
        if not channel_id:
            raise PanelValidationError(
                "Defina channel_id no anúncio ou o canal padrão de Conteúdo."
            )
        message = self._bot.create_message(
            str(channel_id), embeds=[current.embed_dict()]
        )
        updated = replace(
            current, status="published", channel_id=str(channel_id),
            message_id=str(message.id), published_at=self._now_iso(),
            updated_at=self._now_iso(),
        )
        self._announcements.save(updated)
        return updated.to_dict()

    # moderação: ação manual registrada (timeout/kick/ban pelo bot)
    def create_moderation_case(
        self, access_token: str, guild_id: int, payload: object,
        *, user: dict | None = None,
    ) -> dict[str, object]:
        self._authorize(access_token, guild_id)
        data = self._payload_dict(payload)
        self._check_unknown(data, {
            "action", "target_user_id", "target_name", "reason",
            "duration_minutes",
        })
        action = str(data.get("action") or "")
        if action not in ("warn", "note", "timeout", "kick", "ban"):
            raise PanelValidationError(
                "action deve ser warn, note, timeout, kick ou ban."
            )
        target = str(data.get("target_user_id") or "").strip()
        if not target.isdigit():
            raise PanelValidationError(
                "target_user_id deve ser o ID numérico do usuário."
            )
        reason = str(data.get("reason") or "").strip()
        duration = data.get("duration_minutes")
        if action == "timeout":
            if isinstance(duration, bool) or not isinstance(duration, int) \
                    or not 1 <= duration <= 28 * 24 * 60:
                raise PanelValidationError(
                    "duration_minutes do timeout deve ficar entre 1 e 40320 "
                    "(28 dias, limite do Discord)."
                )
        elif duration is not None:
            raise PanelValidationError(
                "duration_minutes só vale para action=timeout."
            )
        # Ação no Discord primeiro: se o bot não tem permissão/hierarquia,
        # nada é registrado como feito (502 para o painel).
        if action == "timeout":
            until = datetime.fromtimestamp(
                self._clock(), UTC
            ) + timedelta(minutes=int(duration))
            self._bot.timeout_member(
                str(guild_id), target,
                until_iso=until.isoformat().replace("+00:00", "Z"),
                reason=reason,
            )
        elif action == "kick":
            self._bot.kick_member(str(guild_id), target, reason=reason)
        elif action == "ban":
            self._bot.ban_member(str(guild_id), target, reason=reason)
        case = ModerationCase(
            id=new_case_id(), guild_id=str(guild_id), action=action,
            target_user_id=target,
            target_name=str(data.get("target_name") or "").strip(),
            reason=reason,
            actor_user_id=str((user or {}).get("id") or ""),
            actor_name=str(
                (user or {}).get("display_name")
                or (user or {}).get("username") or ""
            ),
            duration_minutes=int(duration) if action == "timeout" else None,
            created_at=self._now_iso(),
        )
        self._moderation_cases.save(case)
        result = case.to_dict()
        config = self._module_config(guild_id, "moderacao")
        log_channel = config.settings.get("log_channel_id")
        result["log_posted"] = False
        if log_channel:
            try:
                self._bot.create_message(str(log_channel), embeds=[{
                    "title": f"Moderação: {action}",
                    "description": (
                        f"Usuário <@{target}>"
                        + (f" — {reason}" if reason else "")
                    ),
                }])
                result["log_posted"] = True
            except DiscordAPIError:
                result["log_posted"] = False
        return result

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


    # --- área privada do time (docs/admin-area.md) -------------------------
    def is_admin(self, user_id: str | int | None) -> bool:
        return self._config.is_admin(user_id)

    def require_admin(self, user_id: str | int | None) -> None:
        if not self.is_admin(user_id):
            raise PanelForbiddenError(
                "Área restrita ao time da MabGeek. "
                "Seu usuário não está em SOPHIA_ADMIN_USER_IDS."
            )

    def record_audit(self, action: str, *, actor_id: str = "",
                     actor_name: str = "", guild_id: int | None = None,
                     details: dict | None = None) -> None:
        """Registra evento; falha de auditoria nunca derruba a operação."""
        try:
            self._audit.append(AuditEvent(
                action=action, actor_id=str(actor_id), actor_name=actor_name,
                guild_id=guild_id, details=details or {},
            ))
        except Exception:  # auditoria é observabilidade, não caminho crítico
            pass

    def admin_events(self, user_id, *, limit: int = 100,
                     action: str | None = None,
                     guild_id: int | None = None,
                     authorized: bool = False) -> list[dict]:
        if not authorized:
            self.require_admin(user_id)
        return [
            event.to_dict()
            for event in self._audit.list_recent(
                limit=limit, action=action, guild_id=guild_id
            )
        ]

    def admin_overview(self, user_id, *, metrics: dict | None = None,
                       authorized: bool = False) -> dict:
        """Dashboard do time: status dos serviços + visão geral (só admin).

        O bot é sondado pela REST do Discord (listar servidores): prova
        token/rede, não a presença no Gateway — isso segue no Discord/log.
        Falha da sonda degrada o status em vez de derrubar o dashboard.
        """
        if not authorized:
            self.require_admin(user_id)
        bot_status: dict[str, object] = {
            "reachable": False, "guilds_total": 0, "presence": self._config.presence,
        }
        bot_guilds: dict[int, str] = {}
        try:
            guilds = self._bot.list_guilds()
            bot_guilds = {int(g.id): g.name for g in guilds}
            bot_status.update(reachable=True, guilds_total=len(bot_guilds))
            self._bot_guilds_cache = (self._clock(), set(bot_guilds))
        except DiscordAPIError:
            bot_status["error"] = "Discord não respondeu à sonda do bot."
        configs = {c.guild_id: c for c in self._guilds.list_all()}
        panels = self._reactions.list_all()
        bindings = self._roles.list_all()
        guild_ids = sorted(set(bot_guilds) | set(configs))
        return {
            "services": {
                "panel": metrics or {"up": True},
                "bot": bot_status,
                "storage": self._config.storage.safe_summary(),
            },
            "totals": {
                "guilds_with_sophia": len(bot_guilds),
                "guild_configs": len(configs),
                "reaction_role_panels": len(panels),
                "button_role_bindings": len(bindings),
                "audit_events": self._audit.count(),
                "admin_users_configured": len(self._config.admin_user_ids),
            },
            "guilds": [
                {
                    "id": str(guild_id),
                    "name": bot_guilds.get(guild_id)
                    or (configs[guild_id].guild_name if guild_id in configs else ""),
                    "sophia_present": guild_id in bot_guilds,
                    "config": configs[guild_id].to_dict() if guild_id in configs else None,
                    "reaction_role_panels": sum(
                        1 for panel in panels if panel.guild_id == guild_id
                    ),
                    "button_role_bindings": sum(
                        1 for b in bindings if b.guild_id == guild_id
                    ),
                }
                for guild_id in guild_ids
            ],
            "recent_events": [
                event.to_dict() for event in self._audit.list_recent(limit=20)
            ],
        }



    # --- contas próprias do time (usuário/senha individual) -----------------
    def authenticate_admin(self, username: str, password: str) -> AdminUser | None:
        """Login usuário/senha; bloqueio temporário após falhas repetidas."""
        try:
            name = validate_username(username)
        except AdminUserError:
            verify_password(password, _DUMMY_HASH)
            return None
        now = self._clock()
        failures = [t for t in self._login_failures.get(name, []) if now - t < 300]
        self._login_failures[name] = failures
        if len(failures) >= 5:
            return None
        user = self._admin_users.get(name)
        stored = user.password_hash if user else _DUMMY_HASH
        ok = verify_password(password, stored)
        if not ok or user is None or user.disabled:
            failures.append(now)
            return None
        self._login_failures.pop(name, None)
        return user

    def admin_login_locked(self, username: str) -> bool:
        try:
            name = validate_username(username)
        except AdminUserError:
            return False
        now = self._clock()
        return len([t for t in self._login_failures.get(name, [])
                    if now - t < 300]) >= 5

    # --- RBAC dinâmico: perfil -> permissões -> funcionalidades -----------
    def permissions_for_profile(self, profile_id: str) -> frozenset[str]:
        """Funcionalidades efetivas do perfil (só itens ativos).

        Perfil cadastrado na tela manda; perfil legado sem cadastro cai no
        mapa fixo de ``bot/admin_users.py`` (compatibilidade).
        """
        profile = self._profiles.get((profile_id or "").strip().lower())
        if profile is None:
            from ..bot.admin_users import permissions_for
            return permissions_for(profile_id)
        if not profile.active:
            return frozenset()
        features: set[str] = set()
        for permission_id in profile.permission_ids:
            permission = self._permissions.get(permission_id)
            if permission is None or not permission.active:
                continue
            for feature_id in permission.feature_ids:
                feature = self._features.get(feature_id)
                if feature is not None and feature.active:
                    features.add(feature_id)
        return frozenset(features)

    def _validate_profile_id(self, profile: str) -> str:
        name = (profile or "").strip().lower()
        registered = self._profiles.get(name)
        if registered is not None:
            if not registered.active:
                raise AdminUserError(f"Perfil desativado: {name}")
            return name
        return validate_profile(name)  # legado ou erro com os perfis fixos

    def _user_dict(self, user: AdminUser) -> dict:
        data = user.public_dict()
        data["permissions"] = sorted(self.permissions_for_profile(user.profile))
        return data

    def _active_admins(self, *, excluding: str = "") -> int:
        return sum(
            1 for user in self._admin_users.list_all()
            if user.username != excluding and not user.disabled
            and "users.manage" in self.permissions_for_profile(user.profile)
        )

    def _guard_last_admin(self, user: AdminUser, *, action: str) -> None:
        """Não deixa a área do time sem ninguém que gerencie usuários."""
        if (not user.disabled
                and "users.manage" in self.permissions_for_profile(user.profile)
                and self._active_admins(excluding=user.username) == 0):
            raise AdminUserError(
                f"Não é possível {action} o último usuário ativo com "
                "users.manage; crie outro administrador antes.")

    def list_admin_users(self) -> list[dict]:
        return [self._user_dict(user) for user in self._admin_users.list_all()]

    def create_admin_user(self, username: str, password: str,
                          *, created_by: str, profile: str = "operator") -> dict:
        name = validate_username(username)
        if self._admin_users.get(name) is not None:
            raise AdminUserError(f"Usuário admin já existe: {name}")
        user = AdminUser(username=name, password_hash=hash_password(password),
                         created_by=created_by,
                         profile=self._validate_profile_id(profile))
        self._admin_users.save(user)
        return self._user_dict(user)

    def update_admin_user(self, username: str, *, password: str | None = None,
                          disabled: bool | None = None,
                          profile: str | None = None) -> dict:
        name = validate_username(username)
        user = self._admin_users.get(name)
        if user is None:
            raise PanelNotFoundError("Usuário admin não encontrado.")
        from dataclasses import replace as _replace
        changes: dict = {}
        if password is not None:
            changes["password_hash"] = hash_password(password)
        if disabled is not None:
            changes["disabled"] = bool(disabled)
        if profile is not None:
            changes["profile"] = self._validate_profile_id(profile)
        updated = _replace(user, **changes)
        loses_admin = (
            "users.manage" in self.permissions_for_profile(user.profile)
            and not user.disabled
            and (updated.disabled or "users.manage" not in
                 self.permissions_for_profile(updated.profile))
        )
        if loses_admin:
            self._guard_last_admin(user, action="desativar/rebaixar")
        self._admin_users.save(updated)
        return self._user_dict(updated)

    def delete_admin_user(self, username: str) -> None:
        name = validate_username(username)
        user = self._admin_users.get(name)
        if user is None:
            raise PanelNotFoundError("Usuário admin não encontrado.")
        self._guard_last_admin(user, action="excluir")
        self._admin_users.delete(name)

    # --- CRUD de perfis/permissões/funcionalidades -------------------------
    # Mesmo contrato nas três entidades de bot/registry.py: listar, criar
    # (código único), editar (código imutável) e excluir com guarda de
    # referência (nada some enquanto outro cadastro aponta para ele).
    def _rbac_repositories(self) -> dict:
        return {"profiles": self._profiles, "permissions": self._permissions,
                "features": self._features}

    def list_rbac(self, kind: str) -> list[dict]:
        return [item.to_dict() for item in self._rbac_repositories()[kind].list_all()]

    def _rbac_entity(self, kind: str, payload: dict, *, existing=None):
        if not isinstance(payload, dict):
            raise PanelValidationError("JSON inválido.")
        code = str(payload.get("id") or (existing.id if existing else "")).strip().lower()
        name = str(payload.get("name") or (existing.name if existing else "")).strip()
        description = str(payload.get("description",
                                      existing.description if existing else "") or "")
        active = payload.get("active", existing.active if existing else True)
        created_at = existing.created_at if existing else now_iso()
        common = {"id": code, "name": name, "description": description,
                  "active": bool(active), "created_at": created_at,
                  "updated_at": now_iso()}
        try:
            if kind == "features":
                return Feature(**common)
            if kind == "permissions":
                feature_ids = payload.get(
                    "feature_ids",
                    list(existing.feature_ids) if existing else [])
                if not isinstance(feature_ids, list):
                    raise PanelValidationError("feature_ids deve ser uma lista.")
                missing = [f for f in feature_ids if self._features.get(str(f)) is None]
                if missing:
                    raise PanelValidationError(
                        f"Funcionalidade(s) inexistente(s): {', '.join(map(str, missing))}")
                return Permission(feature_ids=tuple(str(f) for f in feature_ids),
                                  **common)
            permission_ids = payload.get(
                "permission_ids",
                list(existing.permission_ids) if existing else [])
            if not isinstance(permission_ids, list):
                raise PanelValidationError("permission_ids deve ser uma lista.")
            missing = [x for x in permission_ids
                       if self._permissions.get(str(x)) is None]
            if missing:
                raise PanelValidationError(
                    f"Permissão(ões) inexistente(s): {', '.join(map(str, missing))}")
            return Profile(permission_ids=tuple(str(x) for x in permission_ids),
                           **common)
        except PanelValidationError:
            raise
        except ValueError as exc:  # validação da entidade (código/nome)
            raise PanelValidationError(str(exc)) from exc

    def create_rbac(self, kind: str, payload: dict) -> dict:
        entity = self._rbac_entity(kind, payload)
        repository = self._rbac_repositories()[kind]
        if repository.get(entity.id) is not None:
            raise PanelValidationError(f"Código já existe: {entity.id}")
        repository.save(entity)
        return entity.to_dict()

    def update_rbac(self, kind: str, code: str, payload: dict) -> dict:
        repository = self._rbac_repositories()[kind]
        existing = repository.get((code or "").strip().lower())
        if existing is None:
            raise PanelNotFoundError("Cadastro não encontrado.")
        if isinstance(payload, dict) and payload.get("id") not in (None, existing.id):
            raise PanelValidationError("O código é imutável; crie outro cadastro.")
        entity = self._rbac_entity(kind, payload, existing=existing)
        repository.save(entity)
        return entity.to_dict()

    def delete_rbac(self, kind: str, code: str) -> None:
        repository = self._rbac_repositories()[kind]
        key = (code or "").strip().lower()
        if repository.get(key) is None:
            raise PanelNotFoundError("Cadastro não encontrado.")
        if kind == "features":
            users = [p.id for p in self._permissions.list_all()
                     if key in p.feature_ids]
            if users:
                raise PanelValidationError(
                    f"Funcionalidade em uso pela(s) permissão(ões): "
                    f"{', '.join(users)}. Remova dela(s) antes de excluir.")
        elif kind == "permissions":
            users = [p.id for p in self._profiles.list_all()
                     if key in p.permission_ids]
            if users:
                raise PanelValidationError(
                    f"Permissão em uso pelo(s) perfil(is): {', '.join(users)}. "
                    "Remova dele(s) antes de excluir.")
        else:
            users = [u.username for u in self._admin_users.list_all()
                     if u.profile == key]
            if users:
                raise PanelValidationError(
                    f"Perfil em uso pelo(s) usuário(s): {', '.join(users)}. "
                    "Troque o perfil dele(s) antes de excluir.")
        repository.delete(key)
