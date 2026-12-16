"""Configuração do painel de administração — somente variáveis de ambiente.

Segredos (nunca em código/arquivo do repo, nunca para o navegador):
``DISCORD_CLIENT_ID``, ``DISCORD_CLIENT_SECRET``, ``DISCORD_REDIRECT_URI``,
``SOPHIA_SESSION_SECRET`` e ``DISCORD_BOT_TOKEN`` (este último só no
back-end: listar servidores/canais/cargos e publicar painéis de cargos
por reação; nunca vai para o navegador).

Demais variáveis:
- ``SOPHIA_PANEL_HOST`` / ``SOPHIA_PANEL_PORT``: onde o painel escuta
  (padrão ``127.0.0.1:8000`` — atrás de proxy reverso com HTTPS em produção).
- ``SOPHIA_GUILD_CONFIGS_FILE`` / ``SOPHIA_BUTTON_ROLES_FILE`` /
  ``SOPHIA_REACTION_ROLES_FILE``: mesmos JSON compartilhados com o bot.
- ``SOPHIA_BOT_PRESENCE``: presença global exibida (somente leitura) no painel.
- ``SOPHIA_METRICS_TOKEN``: token opcional do ``GET /metrics`` (Prometheus);
  sem ele, o endpoint responde sem autenticação — só em rede interna
  (``docs/monitoring.md``).
- ``SOPHIA_ADMIN_USER_IDS``: IDs Discord do time (separados por vírgula)
  com acesso à área privada de administração (``docs/admin-area.md``);
  vazio = ninguém acessa a visão do time.
- ``SOPHIA_AUDIT_EVENTS_FILE``: JSON de auditoria no backend local.
- ``SOPHIA_REGISTRY_FILE``: JSON de cadastros/sessões persistentes no
  fallback local (sessão do usuário sobrevive a reiniciar o painel).
- ``SOPHIA_STORAGE_BACKEND`` / ``SOPHIA_MONGODB_URI`` /
  ``SOPHIA_DATABASE_URL``: mesma persistência do bot (``docs/database.md``);
  bot e painel precisam apontar para o mesmo backend.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from ..bot.config import DEFAULT_PRESENCE
from ..bot.storage import StorageConfig
from ..client import TOKEN_ENV, MissingTokenError
from ..sso.config import SsoConfig

PANEL_HOST_ENV = "SOPHIA_PANEL_HOST"
PANEL_PORT_ENV = "SOPHIA_PANEL_PORT"
GUILD_CONFIGS_FILE_ENV = "SOPHIA_GUILD_CONFIGS_FILE"
BUTTON_ROLES_FILE_ENV = "SOPHIA_BUTTON_ROLES_FILE"
REACTION_ROLES_FILE_ENV = "SOPHIA_REACTION_ROLES_FILE"
PRESENCE_ENV = "SOPHIA_BOT_PRESENCE"
METRICS_TOKEN_ENV = "SOPHIA_METRICS_TOKEN"
ADMIN_USER_IDS_ENV = "SOPHIA_ADMIN_USER_IDS"
AUDIT_EVENTS_FILE_ENV = "SOPHIA_AUDIT_EVENTS_FILE"
ADMIN_USERS_FILE_ENV = "SOPHIA_ADMIN_USERS_FILE"
REGISTRY_FILE_ENV = "SOPHIA_REGISTRY_FILE"

#: Escopos mínimos do painel: quem é o usuário + servidores dele.
REQUIRED_SCOPES = ("identify", "guilds")


@dataclass(frozen=True)
class PanelConfig:
    """Configuração imutável do processo do painel."""

    sso: SsoConfig
    bot_token: str = field(repr=False)
    host: str = "127.0.0.1"
    port: int = 8000
    guild_configs_file: str = "guild_configs.json"
    button_roles_file: str = "button_roles.json"
    reaction_roles_file: str = "reaction_roles.json"
    presence: str = DEFAULT_PRESENCE
    metrics_token: str | None = None
    admin_user_ids: frozenset[str] = frozenset()
    audit_events_file: str = "audit_events.json"
    admin_users_file: str = "admin_users.json"
    registry_file: str = "registry.json"
    # Persistência compartilhada com o bot (JSON/MongoDB/relacional/hybrid).
    storage: StorageConfig = field(default_factory=StorageConfig)

    def __post_init__(self) -> None:
        # O painel sempre pede identify+guilds, mesmo se o ambiente
        # restringir DISCORD_OAUTH_SCOPES (senão não lista servidores).
        scopes = tuple(dict.fromkeys((*self.sso.scopes, *REQUIRED_SCOPES)))
        if scopes != self.sso.scopes:
            object.__setattr__(self, "sso", replace(self.sso, scopes=scopes))
        object.__setattr__(
            self, "admin_user_ids",
            frozenset(str(uid).strip() for uid in self.admin_user_ids if str(uid).strip()),
        )
        if not 1 <= self.port <= 65535:
            raise ValueError(f"porta do painel inválida: {self.port}")

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> PanelConfig:
        env: Mapping[str, str] = os.environ if environ is None else environ
        sso = SsoConfig.from_env(env)  # levanta MissingSsoConfigError
        bot_token = (env.get(TOKEN_ENV) or "").strip()
        if not bot_token:
            raise MissingTokenError(
                f"Variável de ambiente {TOKEN_ENV} não definida. O painel usa o "
                "token do bot somente no back-end, para listar os servidores "
                "onde a Sophia está; ele nunca vai para o navegador."
            )
        port_raw = (env.get(PANEL_PORT_ENV) or "").strip()
        return cls(
            sso=sso,
            bot_token=bot_token,
            host=(env.get(PANEL_HOST_ENV) or "127.0.0.1").strip() or "127.0.0.1",
            port=int(port_raw) if port_raw else 8000,
            guild_configs_file=env.get(GUILD_CONFIGS_FILE_ENV) or "guild_configs.json",
            button_roles_file=env.get(BUTTON_ROLES_FILE_ENV) or "button_roles.json",
            reaction_roles_file=env.get(REACTION_ROLES_FILE_ENV) or "reaction_roles.json",
            presence=(env.get(PRESENCE_ENV) or DEFAULT_PRESENCE).strip() or DEFAULT_PRESENCE,
            metrics_token=(env.get(METRICS_TOKEN_ENV) or "").strip() or None,
            admin_user_ids=frozenset(
                part.strip()
                for part in re.split(r"[,;\s]+", env.get(ADMIN_USER_IDS_ENV) or "")
                if part.strip()
            ),
            audit_events_file=env.get(AUDIT_EVENTS_FILE_ENV) or "audit_events.json",
            admin_users_file=env.get(ADMIN_USERS_FILE_ENV) or "admin_users.json",
            registry_file=env.get(REGISTRY_FILE_ENV) or "registry.json",
            storage=StorageConfig.from_env(
                env,
                guild_configs_file=env.get(GUILD_CONFIGS_FILE_ENV) or "guild_configs.json",
                reaction_roles_file=env.get(REACTION_ROLES_FILE_ENV) or "reaction_roles.json",
                button_roles_file=env.get(BUTTON_ROLES_FILE_ENV) or "button_roles.json",
                audit_events_file=env.get(AUDIT_EVENTS_FILE_ENV) or "audit_events.json",
                admin_users_file=env.get(ADMIN_USERS_FILE_ENV) or "admin_users.json",
                registry_file=env.get(REGISTRY_FILE_ENV) or "registry.json",
            ),
        )

    def safe_summary(self) -> dict[str, object]:
        """Resumo para logs/--check, sem revelar nenhum segredo."""
        return {
            "host": self.host,
            "port": self.port,
            "scopes": list(self.sso.scopes),
            "redirect_uri": self.sso.redirect_uri,
            "cookie_secure": self.sso.cookie_secure,
            "guild_configs_file": self.guild_configs_file,
            "button_roles_file": self.button_roles_file,
            "reaction_roles_file": self.reaction_roles_file,
            "presence": self.presence,
            **self.storage.safe_summary(),
            "metrics_token_defined": bool(self.metrics_token),
            "admin_users_configured": len(self.admin_user_ids),
            "audit_events_file": self.audit_events_file,
            "registry_file": self.registry_file,
            "session_ttl_seconds": self.sso.session_ttl_seconds,
            "session_persistent": True,
            "bot_token_defined": bool(self.bot_token),
            "client_secret_defined": bool(self.sso.client_secret),
        }


    def is_admin(self, user_id: str | int | None) -> bool:
        """Usuário do time autorizado à área privada? (lista do ambiente)."""
        return user_id is not None and str(user_id) in self.admin_user_ids
