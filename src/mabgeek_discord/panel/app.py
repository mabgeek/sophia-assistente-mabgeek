"""Aplicação HTTP do painel (roteamento puro, testável sem socket).

``PanelApp.handle(method, path, headers, body)`` devolve ``HttpResponse``;
o servidor stdlib (``server.py``) só traduz socket ↔ esta interface.
Rotas:

- ``GET  /``                            tela do painel (login/servidores/config)
- ``GET  /static/app.js|styles.css``    front-end simples (sem build)
- ``GET  /auth/discord/login``          inicia SSO (identify + guilds)
- ``GET  /auth/discord/callback``       conclui SSO e abre a sessão persistente
  do painel no servidor (validade rolante de 7 dias, refresh automático)
- ``GET  /auth/me`` / ``GET /api/me``   usuário logado (+ CSRF no /api/me)
- ``POST /auth/logout``                 encerra a sessão (exige CSRF)
- ``GET  /api/frontend/bootstrap``      contrato do front (guilds+módulos+
  breadcrumb+estado/preferências restaurados do usuário)
- ``GET|PUT /api/frontend/state``       estado do usuário (servidor/módulo/
  breadcrumb/tema/idioma; PUT exige CSRF)
- ``GET  /api/frontend/sessions``       sessões ativas do usuário (dispositivos)
- ``DELETE /api/frontend/sessions/<id>`` revoga uma sessão (CSRF)
- ``POST /api/frontend/sessions/revoke-all`` encerra todas (CSRF)
- ``GET|DELETE|POST /api/admin/sessions...`` sessões de um usuário (users.manage)
- ``GET  /api/guilds/<id>/modules/<m>`` dados reais do módulo (por guild_id)
- ``PUT  /api/guilds/<id>/modules/<m>/config`` configura módulo (admin+CSRF)
- ``POST /api/guilds/<id>/modules/suporte/tickets`` abre ticket (CSRF)
- ``PUT  .../suporte/tickets/<ticket>`` atualiza ticket (CSRF)
- ``POST /api/guilds/<id>/modules/conteudo/announcements`` cria anúncio
- ``PUT|DELETE .../conteudo/announcements/<id>`` edita/exclui anúncio
- ``POST .../conteudo/announcements/<id>/approve|publish`` aprova/publica
- ``POST /api/guilds/<id>/modules/moderacao/cases`` ação de moderação
- ``GET  /api/guilds``                  servidores administráveis do usuário
- ``GET  /api/guilds/<id>``             config + botões de cargo do servidor
- ``PUT  /api/guilds/<id>/config``      edita config (admin + CSRF)
- ``GET|PUT /api/guilds/<id>/commands`` catálogo/toggle de comandos (PUT: CSRF)
- ``PUT  /api/guilds/<id>/button-roles`` substitui botões (admin + CSRF)
- ``GET  /api/guilds/<id>/channels``    canais de texto (admin)
- ``GET  /api/guilds/<id>/roles``       cargos do servidor (admin)
- ``GET|POST /api/guilds/<id>/reaction-roles``            lista/cria painéis
- ``PUT|DELETE /api/guilds/<id>/reaction-roles/<panel>``  edita/exclui painel
- ``POST /api/guilds/<id>/reaction-roles/<panel>/publish`` publica no Discord
- ``GET|POST /api/admin/users``         CRUD de usuários do time (users.manage)
- ``PUT|DELETE /api/admin/users/<u>``   edita/exclui usuário (users.manage)
- ``GET|POST /api/admin/profiles``      CRUD de perfis RBAC (users.manage)
- ``GET|POST /api/admin/permissions``   CRUD de permissões RBAC (users.manage)
- ``GET|POST /api/admin/features``      CRUD de funcionalidades (users.manage)
- ``PUT|DELETE .../<codigo>``           edita/exclui perfil/permissão/funcionalidade
- ``GET  /api/admin/overview``          dashboard do time (só SOPHIA_ADMIN_USER_IDS)
- ``GET  /api/admin/events``            registro de eventos/auditoria (só time)
- ``GET  /healthz``                     saúde do processo
- ``GET  /metrics``                     métricas Prometheus (token opcional)
"""

from __future__ import annotations

import contextvars
import hmac
import json
import secrets
import time
import urllib.parse
from collections.abc import Callable
from pathlib import Path

from ..bot.admin_users import (
    ADMIN_COOKIE_NAME,
    AdminUserError,
    sign_admin_session,
    verify_admin_session,
)
from ..client import DiscordAPIError
from ..sso.config import SESSION_COOKIE_NAME, STATE_COOKIE_NAME
from ..sso.domain import Session as SsoSession
from ..sso.handlers import HttpResponse, begin_login_handler
from ..sso.oauth import OAuthError
from ..sso.service import SsoService
from ..sso.session import InvalidSessionError, read_cookie
from .domain import (
    PanelValidationError,
    binding_to_dict,
    parse_guild_id,
    validate_bindings_update,
    validate_config_update,
    validate_reaction_panel_payload,
)
from .metrics import MetricsRegistry
from .service import PanelForbiddenError, PanelNotFoundError, PanelService
from .sessions import PanelSession, PanelSessionStore

_STATIC_DIR = Path(__file__).parent / "static"
_STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/static/styles.css": ("styles.css", "text/css; charset=utf-8"),
}
_MAX_BODY_BYTES = 64 * 1024

_SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' https://cdn.discordapp.com; "
        "style-src 'self'; script-src 'self'; frame-ancestors 'none'; "
        "base-uri 'self'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Cache-Control": "no-store",
}


# Cookie de sessão renovado (validade rolante) aguardando a resposta atual.
# ContextVar: ThreadingHTTPServer atende cada requisição na sua thread.
_RENEWED_COOKIE: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "sophia_renewed_session_cookie", default=None
)


def _json(status: int, payload: dict, cookies: tuple[str, ...] = ()) -> HttpResponse:
    return HttpResponse(
        status=status,
        headers={"Content-Type": "application/json; charset=utf-8", **_SECURITY_HEADERS},
        body=json.dumps(payload, ensure_ascii=False),
        set_cookies=cookies,
    )


def _error(status: int, message: str) -> HttpResponse:
    return _json(status, {"error": message})


class PanelApp:
    """Painel de administração da Sophia (SSO + API JSON + telas pt-BR)."""

    def __init__(
        self,
        *,
        sso_service: SsoService,
        panel_service: PanelService,
        session_store: PanelSessionStore | None = None,
        clock: Callable[[], float] = time.time,
        metrics: MetricsRegistry | None = None,
        metrics_token: str | None = None,
    ) -> None:
        self._sso = sso_service
        self._panel = panel_service
        sso_config = getattr(sso_service, "config", None)
        self._sessions = session_store or PanelSessionStore(
            secret=getattr(sso_config, "session_secret", ""),
            ttl_seconds=getattr(sso_config, "session_ttl_seconds", 7 * 24 * 60 * 60),
        )
        self._clock = clock
        self._metrics = metrics or MetricsRegistry(clock=clock)
        # Token opcional de coleta (SOPHIA_METRICS_TOKEN); vazio = sem token,
        # só para rede interna (docs/monitoring.md).
        self._metrics_token = (metrics_token or "").strip() or None
        # Sessões do login usuário/senha do time (server-side, em memória).
        self._admin_sessions = PanelSessionStore()

    # --- entrada -----------------------------------------------------------
    def handle(
        self,
        method: str,
        raw_path: str,
        headers: dict[str, str] | None = None,
        body: bytes = b"",
    ) -> HttpResponse:
        headers = {k.lower(): v for k, v in (headers or {}).items()}
        parsed = urllib.parse.urlparse(raw_path)
        path = parsed.path.rstrip("/") or "/"
        query = urllib.parse.parse_qs(parsed.query)
        started = time.monotonic()
        token = _RENEWED_COOKIE.set(None)
        try:
            response = self._handle(method.upper(), path, query, headers, body)
            renewed = _RENEWED_COOKIE.get()
        finally:
            _RENEWED_COOKIE.reset(token)
        if renewed and not any(
            cookie.startswith(f"{SESSION_COOKIE_NAME}=")
            for cookie in response.set_cookies
        ):
            response = HttpResponse(
                status=response.status, headers=response.headers, body=response.body,
                set_cookies=(*response.set_cookies, renewed),
            )
        if path not in ("/metrics", "/healthz"):
            self._metrics.record(
                method, path, response.status, time.monotonic() - started
            )
        return response

    def _handle(self, method, path, query, headers, body) -> HttpResponse:
        try:
            response = self._dispatch(method, path, query, headers, body)
            if response.status >= 500:
                self._audit(headers, "panel.error",
                            details={"method": method, "path": path,
                                     "status": response.status})
            return response
        except (PanelValidationError, AdminUserError) as exc:
            return _error(400, str(exc))
        except PanelForbiddenError as exc:
            return _error(403, str(exc))
        except PanelNotFoundError as exc:
            return _error(404, str(exc))
        except (DiscordAPIError, OAuthError):
            # Não vaza corpo da API do Discord nem credenciais.
            return _error(502, "O Discord não respondeu como esperado. Tente de novo.")
        except Exception:  # pragma: no cover - defesa final, sem detalhe interno
            return _error(500, "Erro interno do painel.")

    def _dispatch(self, method, path, query, headers, body) -> HttpResponse:
        if method == "GET" and path in _STATIC_FILES:
            return self._static(path)
        if method == "GET" and path == "/healthz":
            return _json(200, {"ok": True})
        if method == "GET" and path == "/metrics":
            return self._metrics_response(headers)
        if method == "GET" and path == "/auth/discord/login":
            return self._login(headers)
        if method == "GET" and path == "/auth/discord/callback":
            return self._callback(query, headers)
        if method == "GET" and path == "/auth/me":
            return self._auth_me(headers)
        if method == "POST" and path == "/auth/logout":
            return self._logout(headers)
        if method == "GET" and path == "/api/me":
            return self._api_me(headers)
        if method == "GET" and path == "/api/frontend/bootstrap":
            session = self._require_session(headers)
            if isinstance(session, HttpResponse):
                # 401 com auth.configured: front fail-closed (0.8.4)
                # decide sem sessão, sem redirect inválido ao Discord.
                return _json(401, {
                    "error": "Faça login com o Discord para continuar.",
                    "auth": self._panel.auth_payload(),
                    # Convite público do bot (sem sessão): o CTA final da
                    # página principal adiciona a Sophia ao servidor do
                    # usuário; login SSO continua só identify/guilds.
                    "invite_url": self._panel.public_invite_url(),
                })
            payload = self._panel.frontend_bootstrap(
                session.access_token, user_id=session.user_id
            )
            payload["user"] = session.user.to_dict()
            payload["csrf_token"] = session.csrf_token
            payload["session"] = self._session_payload(session)
            payload["sessions"] = self._sessions_contract(session)
            return _json(200, payload)
        if path == "/api/frontend/state" and method in ("GET", "PUT"):
            session = self._require_session(headers)
            if isinstance(session, HttpResponse):
                return session
            if method == "GET":
                state = self._panel.frontend_state(
                    session.access_token, session.user_id
                )
                return _json(200, {"state": state, "breadcrumb": state["breadcrumb"]})
            csrf_error = self._check_csrf(session, headers)
            if csrf_error:
                return csrf_error
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            state = self._panel.update_frontend_state(
                session.access_token, session.user_id, payload
            )
            self._audit(headers, "frontend.state_updated", details={
                "selected_guild_id": state["selected_guild_id"],
                "current_module_id": state["current_module_id"],
                "theme": state["theme"], "locale": state["locale"],
            })
            return _json(200, {"state": state, "breadcrumb": state["breadcrumb"]})
        if path == "/api/frontend/sessions" or path.startswith(
                "/api/frontend/sessions/"):
            return self._session_routes(method, path, headers, body)
        if method == "GET" and path == "/api/guilds":
            session = self._require_session(headers)
            if isinstance(session, HttpResponse):
                return session
            guilds = self._panel.list_guilds(session.access_token)
            return _json(200, {
                "guilds": [g.to_dict() for g in guilds],
                "invite_url": self._panel.invite_url(),
            })
        if path.startswith("/api/admin/"):
            return self._admin_dispatch(method, path, query, headers, body)
        parts = [part for part in path.split("/") if part]
        if len(parts) >= 3 and parts[0] == "api" and parts[1] == "guilds":
            return self._guild_routes(method, parts, headers, body)
        return _error(404, "Página não encontrada.")

    # --- área privada do time ---------------------------------------------
    def _actor(self, headers) -> tuple[str, str]:
        user = self._sso.current_user_or_none(
            read_cookie(headers.get("cookie"), SESSION_COOKIE_NAME),
            now=int(self._clock()),
        )
        return (user.id, user.username) if user else ("", "")

    def _audit(self, headers, action, *, guild_id=None, details=None,
               actor: tuple[str, str] | None = None) -> None:
        actor_id, actor_name = actor or self._actor(headers)
        self._panel.record_audit(
            action, actor_id=actor_id, actor_name=actor_name,
            guild_id=guild_id, details=details,
        )

    def _admin_session(self, headers) -> PanelSession | None:
        token = read_cookie(headers.get("cookie"), ADMIN_COOKIE_NAME)
        data = verify_admin_session(
            self._sso.config.session_secret, token, now=int(self._clock()))
        if not data:
            return None
        session = self._admin_sessions.get(str(data.get("sid") or ""),
                                           now=int(self._clock()))
        if session is None or session.user_id != f"admin:{data.get('u')}":
            return None
        return session

    def _admin_actor(self, headers):
        """(actor_id, actor_name, csrf_session) do time, ou None.

        Aceita login usuário/senha próprio OU SSO Discord de ID do time.
        """
        admin_session = self._admin_session(headers)
        if admin_session is not None:
            username = admin_session.user_id.removeprefix("admin:")
            profile = getattr(admin_session, "profile", "admin")
            return (f"admin:{username}", username, admin_session,
                    profile, self._panel.permissions_for_profile(profile))
        session = self._require_session(headers)
        if isinstance(session, HttpResponse):
            return None
        if not self._panel.is_admin(session.user_id):
            return None
        actor_id, actor_name = self._actor(headers)
        # SSO de ID do time = perfil admin (todas as permissões).
        return (actor_id, actor_name, session, "admin",
                self._panel.permissions_for_profile("admin"))

    def _admin_dispatch(self, method, path, query, headers, body) -> HttpResponse:
        if method == "POST" and path == "/api/admin/login":
            return self._admin_login(headers, body)
        if method == "GET" and path == "/api/admin/me":
            actor = self._admin_actor(headers)
            if actor is None:
                return _error(401, "Faça login na administração do time.")
            return _json(200, {"username": actor[1], "actor_id": actor[0],
                               "profile": actor[3],
                               "permissions": sorted(actor[4]),
                               "csrf_token": actor[2].csrf_token})
        if method == "POST" and path == "/api/admin/logout":
            session = self._admin_session(headers)
            if session is None:
                return _json(200, {"ok": True},
                             (self._admin_cookie("", clear=True),))
            csrf_error = self._check_csrf(session, headers)
            if csrf_error:
                return csrf_error
            username = session.user_id.removeprefix("admin:")
            self._panel.record_audit("admin.logout", actor_id=f"admin:{username}",
                                     actor_name=username)
            self._admin_sessions.delete(session.session_id)
            return _json(200, {"ok": True}, (self._admin_cookie("", clear=True),))
        actor = self._admin_actor(headers)
        if actor is None:
            # Logado no Discord mas fora do time: 403; sem login nenhum: 401.
            sso_session = self._require_session(headers)
            if not isinstance(sso_session, HttpResponse):
                self._audit(headers, "admin.access_denied", details={"path": path})
                raise PanelForbiddenError(
                    "Área restrita ao time da MabGeek. Entre com seu "
                    "usuário/senha de administração ou peça acesso.")
            return _error(401, "Faça login na administração do time.")
        required = {"/api/admin/overview": "dashboard.view",
                    "/api/admin/events": "events.view"}.get(path)
        if any(path == f"/api/admin/{kind}" or
               path.startswith(f"/api/admin/{kind}/")
               for kind in ("users", "profiles", "permissions", "features",
                            "sessions")):
            required = "users.manage"
        if required and required not in actor[4]:
            self._panel.record_audit(
                "admin.permission_denied", actor_id=actor[0],
                actor_name=actor[1],
                details={"path": path, "permission": required,
                         "profile": actor[3]})
            raise PanelForbiddenError(
                f"Seu perfil ({actor[3]}) não tem a permissão {required}.")
        if method == "GET" and path == "/api/admin/overview":
            return _json(200, self._panel.admin_overview(
                actor[0], metrics=self._metrics.snapshot(), authorized=True))
        if method == "GET" and path == "/api/admin/events":
            limit_raw = (query.get("limit") or ["100"])[0]
            try:
                limit = int(limit_raw)
            except ValueError:
                return _error(400, "Parâmetro limit deve ser um número inteiro.")
            guild_raw = (query.get("guild_id") or [None])[0]
            events = self._panel.admin_events(
                actor[0], limit=limit,
                action=(query.get("action") or [None])[0] or None,
                guild_id=parse_guild_id(guild_raw) if guild_raw else None,
                authorized=True)
            return _json(200, {"events": events})
        if path == "/api/admin/sessions" or path.startswith("/api/admin/sessions/"):
            return self._admin_session_routes(method, path, query, headers, body, actor)
        if path == "/api/admin/users" or path.startswith("/api/admin/users/"):
            return self._admin_users_routes(method, path, headers, body, actor)
        for kind in ("profiles", "permissions", "features"):
            if path == f"/api/admin/{kind}" or path.startswith(f"/api/admin/{kind}/"):
                return self._admin_rbac_routes(method, path, headers, body, actor, kind)
        return _error(404, "Página não encontrada.")

    def _admin_cookie(self, value: str, *, clear: bool = False) -> str:
        secure = "; Secure" if self._sso.config.cookie_secure else ""
        max_age = 0 if clear else 12 * 3600
        return (f"{ADMIN_COOKIE_NAME}={value}; Path=/; HttpOnly; "
                f"SameSite=Lax; Max-Age={max_age}{secure}")

    def _admin_login(self, headers, body) -> HttpResponse:
        payload = self._json_body(body)
        if isinstance(payload, HttpResponse):
            return payload
        if not isinstance(payload, dict):
            return _error(400, "JSON inválido.")
        username = str(payload.get("username") or "")
        password = str(payload.get("password") or "")
        user = self._panel.authenticate_admin(username, password)
        if user is None:
            locked = self._panel.admin_login_locked(username)
            self._panel.record_audit(
                "admin.login_failed", actor_id=f"admin:{username.strip().lower()}",
                actor_name=username.strip().lower(),
                details={"locked": locked})
            if locked:
                return _error(429, "Muitas tentativas. Aguarde alguns minutos.")
            return _error(401, "Usuário ou senha inválidos.")
        now = int(self._clock())
        expires_at = now + 12 * 3600
        session_id = secrets.token_urlsafe(32)
        session = self._admin_sessions.create(
            session_id=session_id, user_id=f"admin:{user.username}",
            access_token="", expires_at=expires_at)
        session.profile = user.profile  # RBAC da sessão (perfil do usuário)
        token = sign_admin_session(self._sso.config.session_secret, session_id,
                                   user.username, expires_at)
        self._panel.record_audit("admin.login", actor_id=f"admin:{user.username}",
                                 actor_name=user.username)
        return _json(200, {"username": user.username, "profile": user.profile,
                           "permissions": sorted(
                               self._panel.permissions_for_profile(user.profile)),
                           "csrf_token": session.csrf_token},
                     (self._admin_cookie(token),))

    def _admin_users_routes(self, method, path, headers, body, actor):
        if method == "GET" and path == "/api/admin/users":
            return _json(200, {"users": self._panel.list_admin_users()})
        csrf_error = self._check_csrf(actor[2], headers)
        if csrf_error:
            return csrf_error
        if method == "POST" and path == "/api/admin/users":
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            created = self._panel.create_admin_user(
                str(payload.get("username") or ""),
                str(payload.get("password") or ""), created_by=actor[1],
                profile=str(payload.get("profile") or "operator"))
            self._panel.record_audit("admin.user_created", actor_id=actor[0],
                                     actor_name=actor[1],
                                     details={"username": created["username"]})
            return _json(201, {"user": created})
        username = path.removeprefix("/api/admin/users/")
        if username and "/" not in username and method in ("PUT", "DELETE"):
            if method == "DELETE":
                if username.strip().lower() == actor[1].strip().lower():
                    return _error(400, "Você não pode excluir o próprio usuário.")
                self._panel.delete_admin_user(username)
                self._panel.record_audit("admin.user_deleted", actor_id=actor[0],
                                         actor_name=actor[1],
                                         details={"username": username})
                return _json(200, {"ok": True})
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            updated = self._panel.update_admin_user(
                username,
                password=(str(payload["password"]) if payload.get("password") else None),
                disabled=payload.get("disabled"),
                profile=(str(payload["profile"]) if payload.get("profile") else None))
            self._panel.record_audit("admin.user_updated", actor_id=actor[0],
                                     actor_name=actor[1],
                                     details={"username": username,
                                              "password_changed": bool(payload.get("password")),
                                              "disabled": updated["disabled"],
                                              "profile": updated["profile"]})
            return _json(200, {"user": updated})
        return _error(404, "Página não encontrada.")

    def _admin_rbac_routes(self, method, path, headers, body, actor, kind):
        """CRUD de perfis/permissões/funcionalidades (users.manage + CSRF)."""
        singular = {"profiles": "profile", "permissions": "permission",
                    "features": "feature"}[kind]
        if method == "GET" and path == f"/api/admin/{kind}":
            return _json(200, {kind: self._panel.list_rbac(kind)})
        csrf_error = self._check_csrf(actor[2], headers)
        if csrf_error:
            return csrf_error
        if method == "POST" and path == f"/api/admin/{kind}":
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            created = self._panel.create_rbac(kind, payload)
            self._panel.record_audit(
                f"admin.{singular}_created", actor_id=actor[0],
                actor_name=actor[1], details={"id": created["id"]})
            return _json(201, {singular: created})
        code = urllib.parse.unquote(path.removeprefix(f"/api/admin/{kind}/"))
        if code and "/" not in code and method in ("PUT", "DELETE"):
            if method == "DELETE":
                self._panel.delete_rbac(kind, code)
                self._panel.record_audit(
                    f"admin.{singular}_deleted", actor_id=actor[0],
                    actor_name=actor[1], details={"id": code})
                return _json(200, {"ok": True})
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            updated = self._panel.update_rbac(kind, code, payload)
            self._panel.record_audit(
                f"admin.{singular}_updated", actor_id=actor[0],
                actor_name=actor[1], details={"id": updated["id"]})
            return _json(200, {singular: updated})
        return _error(404, "Página não encontrada.")

    def _guild_routes(self, method, parts, headers, body) -> HttpResponse:
        guild_id = parse_guild_id(parts[2])
        session = self._require_session(headers)
        if isinstance(session, HttpResponse):
            return session
        if method == "GET" and len(parts) == 3:
            return _json(200, self._panel.get_guild(
                session.access_token, guild_id, user_id=session.user_id
            ))
        if len(parts) >= 5 and parts[3] == "modules":
            return self._module_routes(
                method, parts, session, guild_id, headers, body)
        if method == "GET" and len(parts) == 4 and parts[3] in ("channels", "roles"):
            if parts[3] == "channels":
                return _json(200, {
                    "channels": self._panel.list_channels(session.access_token, guild_id)
                })
            return _json(200, {
                "roles": self._panel.list_roles(session.access_token, guild_id)
            })
        if len(parts) == 4 and parts[3] == "commands" and method in ("GET", "PUT"):
            if method == "GET":
                return _json(200, self._panel.list_commands(
                    session.access_token, guild_id))
            csrf_error = self._check_csrf(session, headers)
            if csrf_error:
                return csrf_error
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            result = self._panel.update_command_toggle(
                session.access_token, guild_id, payload)
            self._audit(headers, "guild.commands_updated", guild_id=guild_id,
                        details={"disabled_commands": result["disabled_commands"]})
            return _json(200, result)
        if len(parts) >= 4 and parts[3] == "reaction-roles":
            return self._reaction_routes(method, parts, session, guild_id, headers, body)
        if method == "PUT" and len(parts) == 4 and parts[3] in ("config", "button-roles"):
            csrf_error = self._check_csrf(session, headers)
            if csrf_error:
                return csrf_error
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            if parts[3] == "config":
                changes = validate_config_update(payload)
                config = self._panel.update_config(session.access_token, guild_id, changes)
                self._audit(headers, "guild.config_updated", guild_id=guild_id,
                            details={"fields": sorted(changes)})
                return _json(200, {"config": config.to_dict()})
            bindings = validate_bindings_update(payload, guild_id)
            saved = self._panel.replace_bindings(session.access_token, guild_id, bindings)
            self._audit(headers, "guild.button_roles_updated", guild_id=guild_id,
                        details={"bindings_total": len(saved)})
            return _json(200, {"button_role_bindings": [binding_to_dict(b) for b in saved]})
        return _error(404, "Página não encontrada.")


    def _module_routes(self, method, parts, session, guild_id, headers, body):
        """Módulos por guild_id: leitura + escritas com CSRF e auditoria."""
        module_id = parts[4]
        if method == "GET" and len(parts) == 5:
            return _json(200, self._panel.frontend_module(
                session.access_token, guild_id, module_id,
                user=session.user.to_dict(), user_id=session.user_id))
        csrf_error = self._check_csrf(session, headers)
        if csrf_error:
            return csrf_error
        payload = None
        if method in ("POST", "PUT"):
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
        token = session.access_token
        user = session.user.to_dict()
        if method == "PUT" and len(parts) == 6 and parts[5] == "config":
            data = self._panel.update_module_config(
                token, guild_id, module_id, payload, actor_id=session.user_id)
            self._audit(headers, "module.config_updated", guild_id=guild_id,
                        details={"module_id": module_id,
                                 "enabled": data["config"]["enabled"]})
            return _json(200, {"module_id": module_id, "data": data})
        if module_id == "suporte" and len(parts) >= 6 and parts[5] == "tickets":
            if method == "POST" and len(parts) == 6:
                ticket = self._panel.create_ticket(
                    token, guild_id, payload, user=user)
                self._audit(headers, "support.ticket_created",
                            guild_id=guild_id,
                            details={"ticket_id": ticket["id"],
                                     "category": ticket["category"],
                                     "priority": ticket["priority"]})
                return _json(201, {"ticket": ticket})
            if method == "PUT" and len(parts) == 7:
                ticket = self._panel.update_ticket(
                    token, guild_id, parts[6], payload)
                self._audit(headers, "support.ticket_updated",
                            guild_id=guild_id,
                            details={"ticket_id": ticket["id"],
                                     "status": ticket["status"]})
                return _json(200, {"ticket": ticket})
        if module_id == "conteudo" and len(parts) >= 6 \
                and parts[5] == "announcements":
            if method == "POST" and len(parts) == 6:
                announcement = self._panel.create_announcement(
                    token, guild_id, payload, actor_id=session.user_id)
                self._audit(headers, "content.announcement_created",
                            guild_id=guild_id,
                            details={"announcement_id": announcement["id"],
                                     "status": announcement["status"]})
                return _json(201, {"announcement": announcement})
            if len(parts) == 7 and method in ("PUT", "DELETE"):
                if method == "DELETE":
                    self._panel.delete_announcement(token, guild_id, parts[6])
                    self._audit(headers, "content.announcement_deleted",
                                guild_id=guild_id,
                                details={"announcement_id": parts[6]})
                    return _json(200, {"ok": True})
                announcement = self._panel.update_announcement(
                    token, guild_id, parts[6], payload)
                self._audit(headers, "content.announcement_updated",
                            guild_id=guild_id,
                            details={"announcement_id": announcement["id"],
                                     "status": announcement["status"]})
                return _json(200, {"announcement": announcement})
            if method == "POST" and len(parts) == 8 \
                    and parts[7] in ("approve", "publish"):
                if parts[7] == "approve":
                    announcement = self._panel.approve_announcement(
                        token, guild_id, parts[6])
                    action = "content.announcement_approved"
                else:
                    announcement = self._panel.publish_announcement(
                        token, guild_id, parts[6])
                    action = "content.announcement_published"
                self._audit(headers, action, guild_id=guild_id,
                            details={"announcement_id": announcement["id"],
                                     "status": announcement["status"],
                                     "channel_id": announcement["channel_id"],
                                     "message_id": announcement["message_id"]})
                return _json(200, {"announcement": announcement})
        if module_id == "moderacao" and method == "POST" \
                and len(parts) == 6 and parts[5] == "cases":
            case = self._panel.create_moderation_case(
                token, guild_id, payload, user=user)
            self._audit(headers, "moderation.case_created",
                        guild_id=guild_id,
                        details={"case_id": case["id"],
                                 "action": case["action"],
                                 "target_user_id": case["target_user_id"]})
            return _json(201, {"case": case})
        return _error(404, "Página não encontrada.")

    def _reaction_routes(self, method, parts, session, guild_id, headers, body):
        """CRUD + publicação de painéis de cargos por reação (admin; CSRF)."""
        if method == "GET" and len(parts) == 4:
            panels = self._panel.list_reaction_panels(session.access_token, guild_id)
            return _json(200, {"reaction_role_panels": [p.to_dict() for p in panels]})
        csrf_error = self._check_csrf(session, headers)
        if csrf_error:
            return csrf_error
        if method == "POST" and len(parts) == 4:
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            panel = validate_reaction_panel_payload(payload, guild_id)
            saved = self._panel.create_reaction_panel(
                session.access_token, guild_id, panel
            )
            self._audit(headers, "reaction_panel.created", guild_id=guild_id,
                        details={"panel_id": saved.id, "mode": getattr(saved.mode, "value", str(saved.mode)),
                                 "pairs_total": len(saved.pairs)})
            return _json(201, {"reaction_role_panel": saved.to_dict()})
        if len(parts) == 5 and method in ("PUT", "DELETE"):
            panel_id = parts[4]
            if method == "DELETE":
                self._panel.delete_reaction_panel(
                    session.access_token, guild_id, panel_id
                )
                self._audit(headers, "reaction_panel.deleted", guild_id=guild_id,
                            details={"panel_id": panel_id})
                return _json(200, {"ok": True})
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            panel = validate_reaction_panel_payload(payload, guild_id, panel_id)
            saved = self._panel.update_reaction_panel(
                session.access_token, guild_id, panel
            )
            self._audit(headers, "reaction_panel.updated", guild_id=guild_id,
                        details={"panel_id": saved.id, "mode": getattr(saved.mode, "value", str(saved.mode))})
            return _json(200, {"reaction_role_panel": saved.to_dict()})
        if method == "POST" and len(parts) == 6 and parts[5] == "publish":
            panel = self._panel.publish_reaction_panel(
                session.access_token, guild_id, parts[4]
            )
            self._audit(headers, "reaction_panel.published", guild_id=guild_id,
                        details={"panel_id": panel.id,
                                 "channel_id": str(panel.channel_id),
                                 "message_id": str(panel.message_id or "")})
            return _json(200, {"reaction_role_panel": panel.to_dict()})
        return _error(404, "Página não encontrada.")

    def _metrics_response(self, headers) -> HttpResponse:
        if self._metrics_token:
            provided = headers.get("authorization", "")
            expected = f"Bearer {self._metrics_token}"
            if not hmac.compare_digest(provided, expected):
                return HttpResponse(
                    status=401,
                    headers={"Content-Type": "text/plain; charset=utf-8",
                             **_SECURITY_HEADERS},
                    body="token de métricas ausente ou inválido\n",
                )
        return HttpResponse(
            status=200,
            headers={
                "Content-Type": "text/plain; version=0.0.4; charset=utf-8",
                **_SECURITY_HEADERS,
            },
            body=self._metrics.render(),
        )

    # --- autenticação ------------------------------------------------------
    def _request_origin(self, headers) -> tuple[str | None, str | None]:
        """(scheme, host) públicos da requisição atrás do Caddy/gateway."""
        host = (
            (headers.get("x-forwarded-host") or headers.get("host") or "")
            .split(",")[0].strip().lower()
        ) or None
        proto = (
            (headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
        )
        return (proto if proto in ("http", "https") else None), host

    def _selected_redirect_uri(self, headers) -> str | None:
        scheme, host = self._request_origin(headers)
        return self._sso.config.redirect_uri_for_origin(scheme, host)

    def _cookie_secure(self, headers, redirect_uri: str | None = None) -> bool:
        config = self._sso.config
        if redirect_uri:
            return config.cookie_secure_for(redirect_uri)
        scheme, _host = self._request_origin(headers)
        if scheme:
            return config.cookie_secure_for(f"{scheme}://placeholder")
        return config.cookie_secure_for()

    def _login(self, headers) -> HttpResponse:
        """Inicia o SSO no mesmo host do callback (cookie de state host-only).

        Se o login começa em host fora da allowlist de redirects (ex.: DEV
        nip.io enquanto ``DISCORD_REDIRECT_URI`` aponta para o gateway ELB),
        o cookie de state ficaria preso nesse host e o callback no outro
        host sempre falharia com "State inválido". Nesse caso, manda o
        navegador para o host canônico antes de gravar qualquer cookie;
        com o host alternativo cadastrado em ``DISCORD_REDIRECT_URIS`` (e no
        Developer Portal), o login segue no próprio host.
        """
        scheme, host = self._request_origin(headers)
        selected = self._sso.config.redirect_uri_for_origin(scheme, host)
        if host and selected is None and self._sso.config.canonical_origin:
            return self._with_security(HttpResponse(
                status=302,
                headers={
                    "Location": (
                        f"{self._sso.config.canonical_origin}"
                        "/auth/discord/login"
                    )
                },
            ))
        return self._with_security(
            begin_login_handler(self._sso, selected)
        )

    def _auth_error_redirect(self, reason, secure) -> HttpResponse:
        """Callback sem code/cancelado/erro: home + aviso amigável.

        Nunca devolve JSON cru ao navegador (print da Rebeca 2026-12-17:
        {"error": "Callback sem authorization code."}). O front lê
        ?auth_error=, limpa a URL e mostra toast com volta ao login.
        """
        return self._with_security(HttpResponse(
            status=302,
            headers={"Location": f"/?auth_error={reason}"},
            set_cookies=(self._sso.codec.clear_state_cookie(secure=secure),),
        ))

    def _callback(self, query, headers) -> HttpResponse:
        expected_state = read_cookie(headers.get("cookie"), STATE_COOKIE_NAME)
        now = int(self._clock())
        _scheme, host = self._request_origin(headers)
        selected = self._selected_redirect_uri(headers)
        secure = self._cookie_secure(headers, selected)
        if host and selected is None:
            # Callback em host não cadastrado: o cookie de state (host-only)
            # não existe aqui. Falha fechado com a causa, sem trocar o code.
            message = (
                "Callback do Discord em host não configurado para o SSO; "
                "cadastre este host em DISCORD_REDIRECT_URIS e no Developer "
                "Portal, ou faça login pelo host canônico do ambiente."
            )
            self._panel.record_audit("auth.login_failed",
                                     details={"error": message, "host": host})
            return self._auth_error_redirect("host_not_configured", secure)
        oauth_error = (query.get("error") or [None])[0]
        code = (query.get("code") or [None])[0]
        if oauth_error or not code:
            # Cancelar no Discord volta com error=access_denied (sem code);
            # abrir/atualizar o callback direto também não traz code.
            reason = "cancelled" if oauth_error == "access_denied" else "missing_code"
            self._panel.record_audit(
                "auth.login_failed", details={"error": reason, "host": host})
            return self._auth_error_redirect(reason, secure)
        try:
            result = self._sso.complete_login(
                code=code,
                state=(query.get("state") or [None])[0],
                expected_state=expected_state,
                now=now,
                redirect_uri=selected,
            )
        except OAuthError as exc:
            self._panel.record_audit("auth.login_failed",
                                     details={"error": str(exc)})
            return self._auth_error_redirect("login_failed", secure)
        # Novo login revoga a sessão anterior deste navegador (rotação).
        previous = self._cookie_session(headers, allow_expired=True)
        if previous is not None and previous.session_id != result.session.session_id:
            self._sessions.delete(previous.session_id)
        self._sessions.purge_expired(now=now)
        # Sessão autoritativa no servidor: validade rolante de 7 dias a
        # partir do login e de cada uso válido. O access token do Discord
        # expira antes, mas é renovado pelo refresh token guardado
        # criptografado — a sessão não cai junto com ele.
        expires_at = now + self._sso.config.session_ttl_seconds
        self._sessions.create(
            session_id=result.session.session_id,
            user_id=result.user.id,
            access_token=result.access_token,
            expires_at=expires_at,
            user=result.user,
            issued_at=now,
            refresh_token=result.refresh_token,
            access_token_expires_at=(
                now + result.access_token_expires_in
                if result.access_token_expires_in > 0 else 0
            ),
            scopes=result.scopes,
            user_agent=headers.get("user-agent", ""),
            ip_address=(headers.get("x-forwarded-for", "").split(",")[0].strip()
                        or headers.get("x-real-ip", "")),
        )
        self._panel.ensure_frontend_state(result.user.id)
        self._panel.record_audit(
            "auth.login", actor_id=result.user.id,
            actor_name=result.user.username,
            details={"is_admin": self._panel.is_admin(result.user.id),
                     "profile": "admin" if self._panel.is_admin(result.user.id) else "",
                     "session_persistent": self._sessions.persistent,
                     "session_expires_at": expires_at},
        )
        return HttpResponse(
            status=302,
            headers={"Location": "/", **_SECURITY_HEADERS},
            set_cookies=(
                self._sso.codec.session_cookie(
                    result.session_token, secure=secure
                ),
                self._sso.codec.clear_state_cookie(secure=secure),
            ),
        )

    def _cookie_session(self, headers, *, allow_expired: bool = False):
        token = read_cookie(headers.get("cookie"), SESSION_COOKIE_NAME)
        try:
            return self._sso.codec.decode(
                token, now=int(self._clock()), allow_expired=allow_expired
            )
        except InvalidSessionError:
            return None

    def _require_session(self, headers) -> PanelSession | HttpResponse:
        now = int(self._clock())
        cookie_session = self._cookie_session(headers, allow_expired=True)
        if cookie_session is None:
            return _error(401, "Faça login com o Discord para continuar.")
        if cookie_session.is_expired(now):
            # Limpa o registro se ele também venceu; se outra aba renovou a
            # mesma sessão, o registro válido é preservado.
            self._sessions.get(cookie_session.session_id, now=now)
            return _error(401, "Faça login com o Discord para continuar.")
        session = self._sessions.get(cookie_session.session_id, now=now)
        if session is None or session.user_id != cookie_session.user.id:
            return _error(401, "Sessão encerrada. Faça login com o Discord de novo.")
        refreshed = self._ensure_fresh_tokens(session, now=now)
        if isinstance(refreshed, HttpResponse):
            return refreshed
        # Uso válido rola a validade (7 dias) e renova o cookie junto.
        if self._sessions.roll(session, now=now) or refreshed:
            renewed = self._sso.codec.encode_session(
                SsoSession(
                    user=session.user,
                    issued_at=session.issued_at or cookie_session.issued_at,
                    expires_at=session.expires_at,
                    session_id=session.session_id,
                )
            )
            _RENEWED_COOKIE.set(
                self._sso.codec.session_cookie(
                    renewed, max_age=max(0, session.expires_at - now),
                    secure=self._cookie_secure(headers),
                )
            )
        return session

    def _ensure_fresh_tokens(
        self, session: PanelSession, *, now: int
    ) -> bool | HttpResponse:
        """Renova access/refresh token vencido; True se renovou.

        Refresh revogado/expirado encerra a sessão (401, novo login) sem
        tocar em configurações. Falha transitória do Discord (429/5xx)
        propaga como 502 e preserva a sessão para a próxima tentativa.
        """
        if not session.access_token_expired(now):
            return False
        if not session.refresh_token:
            self._sessions.delete(session.session_id)
            return _error(401, "Sessão encerrada. Faça login com o Discord de novo.")
        try:
            tokens = self._sso.refresh_tokens(session.refresh_token)
        except DiscordAPIError as exc:
            if exc.status in (400, 401):
                self._sessions.delete(session.session_id)
                self._panel.record_audit(
                    "auth.session_revoked", actor_id=session.user_id,
                    actor_name=session.username,
                    details={"reason": "refresh_token_rejected"},
                )
                return _error(
                    401, "Sessão encerrada. Faça login com o Discord de novo."
                )
            raise
        except OAuthError:
            self._sessions.delete(session.session_id)
            return _error(401, "Sessão encerrada. Faça login com o Discord de novo.")
        session.access_token = tokens.access_token
        if tokens.refresh_token:
            session.refresh_token = tokens.refresh_token
        session.access_token_expires_at = (
            now + tokens.expires_in if tokens.expires_in > 0 else 0
        )
        if tokens.scope:
            session.scopes = tuple(tokens.scope.split())
        self._sessions.save(session)
        return True

    def _session_payload(self, session: PanelSession) -> dict:
        return {
            "persistent": self._sessions.persistent,
            "issued_at": session.issued_at,
            "last_seen_at": session.last_seen_at,
            "expires_at": session.expires_at,
            "rolling_ttl_seconds": self._sso.config.session_ttl_seconds,
        }

    def _auth_me(self, headers) -> HttpResponse:
        session = self._require_session(headers)
        if isinstance(session, HttpResponse):
            return _error(401, "Não autenticado.")
        return _json(200, {
            "user": session.user.to_dict(),
            "session": self._session_payload(session),
        })

    def _api_me(self, headers) -> HttpResponse:
        session = self._require_session(headers)
        if isinstance(session, HttpResponse):
            return session
        return _json(200, {
            "user": session.user.to_dict(),
            "csrf_token": session.csrf_token,
            "is_admin": self._panel.is_admin(session.user_id),
            "invite_url": self._panel.invite_url(),
            "session": self._session_payload(session),
        })

    def _sessions_contract(self, session: PanelSession) -> dict:
        """Contrato de sessões para o front (sem estado paralelo no cliente)."""
        now = int(self._clock())
        sessions = self._sessions.list_for_user(
            session.user_id, current_session_id=session.session_id, now=now)
        return {
            "list_url": "/api/frontend/sessions",
            "revoke_url_template": "/api/frontend/sessions/{id}",
            "revoke_all_url": "/api/frontend/sessions/revoke-all",
            "csrf_header": "X-CSRF-Token",
            "active_count": len(sessions),
            "current": next((item for item in sessions if item["current"]), None),
            "sessions": sessions,
        }

    def _session_routes(self, method, path, headers, body) -> HttpResponse:
        session = self._require_session(headers)
        if isinstance(session, HttpResponse):
            return session
        now = int(self._clock())
        if method == "GET" and path == "/api/frontend/sessions":
            return _json(200, self._sessions_contract(session))
        csrf_error = self._check_csrf(session, headers)
        if csrf_error:
            return csrf_error
        if method == "POST" and path == "/api/frontend/sessions/revoke-all":
            payload = self._json_body(body) if body else {}
            if isinstance(payload, HttpResponse):
                return payload
            if not isinstance(payload, dict):
                return _error(400, "JSON inválido.")
            unknown = sorted(set(payload) - {"keep_current"})
            if unknown:
                return _error(400, "Campos desconhecidos: " + ", ".join(unknown))
            keep_current = payload.get("keep_current", True)
            if not isinstance(keep_current, bool):
                return _error(400, "keep_current deve ser verdadeiro ou falso.")
            result = self._sessions.revoke_all(
                session.user_id,
                keep_session_id=session.session_id if keep_current else "",
                now=now)
            self._audit(headers, "auth.sessions_revoked", details={
                "revoked": result["revoked"], "keep_current": keep_current})
            cookies = ()
            if not keep_current:
                _RENEWED_COOKIE.set(None)
                cookies = (self._sso.codec.clear_session_cookie(),)
            return _json(200, {"ok": True, **result,
                               "current_revoked": not keep_current}, cookies)
        if method == "DELETE" and path.startswith("/api/frontend/sessions/"):
            ref = urllib.parse.unquote(path.removeprefix("/api/frontend/sessions/"))
            if not ref or "/" in ref:
                return _error(404, "Sessão não encontrada.")
            result = self._sessions.revoke_ref(
                session.user_id, ref,
                current_session_id=session.session_id, now=now)
            if result is None:
                return _error(404, "Sessão não encontrada.")
            self._audit(headers, "auth.session_revoked_by_user", details={
                "session_ref": ref[:8], "current": result["current"]})
            cookies = ()
            if result["current"]:
                _RENEWED_COOKIE.set(None)
                cookies = (self._sso.codec.clear_session_cookie(),)
            return _json(200, {"ok": True, **result}, cookies)
        return _error(404, "Página não encontrada.")

    def _admin_session_routes(self, method, path, query, headers, body, actor):
        """Sessões de um usuário Discord para o time (users.manage + CSRF)."""
        user_id = (query.get("user_id") or [""])[0].strip()
        if method == "POST" and path == "/api/admin/sessions/revoke-all":
            payload = self._json_body(body) if body else {}
            if isinstance(payload, HttpResponse):
                return payload
            if isinstance(payload, dict) and payload.get("user_id"):
                user_id = str(payload["user_id"]).strip()
        if not user_id.isdigit():
            return _error(400, "Informe user_id (ID do usuário no Discord).")
        now = int(self._clock())
        if method == "GET" and path == "/api/admin/sessions":
            sessions = self._sessions.list_for_user(user_id, now=now)
            return _json(200, {"user_id": user_id, "sessions": sessions,
                               "active_count": len(sessions)})
        csrf_error = self._check_csrf(actor[2], headers)
        if csrf_error:
            return csrf_error
        if method == "POST" and path == "/api/admin/sessions/revoke-all":
            result = self._sessions.revoke_all(user_id, now=now)
            self._panel.record_audit(
                "admin.sessions_revoked", actor_id=actor[0],
                actor_name=actor[1],
                details={"user_id": user_id, "revoked": result["revoked"]})
            return _json(200, {"ok": True, "user_id": user_id, **result})
        if method == "DELETE" and path.startswith("/api/admin/sessions/"):
            ref = urllib.parse.unquote(path.removeprefix("/api/admin/sessions/"))
            result = self._sessions.revoke_ref(user_id, ref, now=now)
            if result is None:
                return _error(404, "Sessão não encontrada.")
            self._panel.record_audit(
                "admin.session_revoked", actor_id=actor[0],
                actor_name=actor[1],
                details={"user_id": user_id, "session_ref": ref[:8]})
            return _json(200, {"ok": True, "user_id": user_id, **result})
        return _error(404, "Página não encontrada.")

    def _logout(self, headers) -> HttpResponse:
        session = self._require_session(headers)
        _RENEWED_COOKIE.set(None)  # logout nunca renova o cookie
        if isinstance(session, HttpResponse):
            # Sem sessão válida: revoga o registro se houver e limpa o cookie.
            cookie_session = self._cookie_session(headers, allow_expired=True)
            if cookie_session is not None:
                self._sessions.delete(cookie_session.session_id)
            return _json(200, {"ok": True}, (self._sso.codec.clear_session_cookie(),))
        csrf_error = self._check_csrf(session, headers)
        if csrf_error:
            return csrf_error
        self._audit(headers, "auth.logout")
        self._sessions.delete(session.session_id)
        return _json(200, {"ok": True}, (self._sso.codec.clear_session_cookie(),))

    @staticmethod
    def _check_csrf(session: PanelSession, headers) -> HttpResponse | None:
        if not session.check_csrf(headers.get("x-csrf-token")):
            return _error(403, "Token CSRF ausente ou inválido. Recarregue a página.")
        return None

    # --- utilidades --------------------------------------------------------
    @staticmethod
    def _json_body(body: bytes) -> object:
        if len(body) > _MAX_BODY_BYTES:
            return _error(413, "Corpo da requisição muito grande.")
        try:
            return json.loads(body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return _error(400, "JSON inválido.")

    @staticmethod
    def _static(path: str) -> HttpResponse:
        filename, content_type = _STATIC_FILES[path]
        content = (_STATIC_DIR / filename).read_text(encoding="utf-8")
        return HttpResponse(
            status=200,
            headers={"Content-Type": content_type, **_SECURITY_HEADERS},
            body=content,
        )

    @staticmethod
    def _with_security(response: HttpResponse) -> HttpResponse:
        return HttpResponse(
            status=response.status,
            headers={**response.headers, **_SECURITY_HEADERS},
            body=response.body,
            set_cookies=response.set_cookies,
        )
