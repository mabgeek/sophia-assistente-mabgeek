"""Servidor HTTP do painel com a stdlib (``http.server``), sem dependências.

Suficiente para a VM da MabGeek: processo leve, atrás de proxy reverso com
HTTPS em produção (o cookie de sessão é ``Secure`` por padrão). A lógica
toda fica em ``PanelApp``; aqui só traduzimos socket ↔ ``handle()``.
"""

from __future__ import annotations

import logging
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ..bot.guilds import GuildConfigService
from ..bot.storage import create_repositories
from ..client import DiscordClient, Transport
from ..sso.service import SsoService
from .app import PanelApp
from .config import PanelConfig
from .service import PanelService
from .sessions import PanelSessionStore

logger = logging.getLogger("mabgeek_discord.panel")

_MAX_BODY_BYTES = 64 * 1024


def build_app(config: PanelConfig, *, transport: Transport | None = None) -> PanelApp:
    """Monta o painel a partir da configuração (transporte injetável p/ testes)."""
    sso_service = SsoService(config.sso, transport=transport)
    # Mesmo backend do bot (JSON/MongoDB/relacional/hybrid, docs/database.md).
    storage = replace(
        config.storage,
        guild_configs_file=config.guild_configs_file,
        reaction_roles_file=config.reaction_roles_file,
        button_roles_file=config.button_roles_file,
        audit_events_file=config.audit_events_file,
        admin_users_file=config.admin_users_file,
        registry_file=config.registry_file,
    )
    repositories = create_repositories(storage)
    logger.info("Persistência do painel: backend %s", repositories.backend)
    panel_service = PanelService(
        config,
        oauth_client=sso_service.oauth,
        bot_client=DiscordClient(config.bot_token, transport=transport),
        guild_service=GuildConfigService(repositories.guild_configs),
        role_repository=repositories.button_roles,
        reaction_repository=repositories.reaction_roles,
        audit_repository=repositories.audit_events,
        admin_user_repository=repositories.admin_users,
        profile_repository=repositories.profiles,
        permission_repository=repositories.permissions,
        feature_repository=repositories.features,
        state_repository=repositories.panel_states,
        module_config_repository=repositories.module_configs,
        support_ticket_repository=repositories.support_tickets,
        announcement_repository=repositories.announcements,
        moderation_case_repository=repositories.moderation_cases,
    )
    # Sessão do usuário persistente no mesmo backend (panel_sessions):
    # reiniciar o painel não desloga ninguém; validade rolante de 7 dias.
    session_store = PanelSessionStore(
        repositories.panel_sessions,
        secret=config.sso.session_secret,
        ttl_seconds=config.sso.session_ttl_seconds,
        user_repository=repositories.users,
    )
    return PanelApp(
        sso_service=sso_service,
        panel_service=panel_service,
        session_store=session_store,
        metrics_token=config.metrics_token,
    )


def make_handler(app: PanelApp) -> type[BaseHTTPRequestHandler]:
    """Handler fino: lê a requisição, chama o app, escreve a resposta."""

    class PanelHandler(BaseHTTPRequestHandler):
        server_version = "SophiaPanel"
        sys_version = ""

        def _handle(self, method: str) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(min(length, _MAX_BODY_BYTES + 1)) if length else b""
            response = app.handle(method, self.path, dict(self.headers.items()), body)
            payload = response.body.encode("utf-8")
            self.send_response(response.status)
            for name, value in response.headers.items():
                self.send_header(name, value)
            for cookie in response.set_cookies:
                self.send_header("Set-Cookie", cookie)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if method != "HEAD":
                self.wfile.write(payload)

        def do_GET(self) -> None:
            self._handle("GET")

        def do_POST(self) -> None:
            self._handle("POST")

        def do_PUT(self) -> None:
            self._handle("PUT")

        def do_DELETE(self) -> None:
            self._handle("DELETE")

        def log_message(self, format: str, *args: object) -> None:
            # Sem query string no log (o callback traz code/state).
            logger.info("%s %s", self.command, self.path.split("?", 1)[0])

    return PanelHandler


def run_panel(config: PanelConfig) -> None:
    """Sobe o painel (bloqueante; Ctrl+C para parar)."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    server = ThreadingHTTPServer((config.host, config.port), make_handler(build_app(config)))
    logger.info("Painel da Sophia em http://%s:%s (Ctrl+C para parar)", config.host, config.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Painel encerrado.")
    finally:
        server.server_close()
