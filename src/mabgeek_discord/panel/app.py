"""Aplicação HTTP do painel (roteamento puro, testável sem socket).

``PanelApp.handle(method, path, headers, body)`` devolve ``HttpResponse``;
o servidor stdlib (``server.py``) só traduz socket ↔ esta interface.
Rotas:

- ``GET  /``                            tela do painel (login/servidores/config)
- ``GET  /static/app.js|styles.css``    front-end simples (sem build)
- ``GET  /auth/discord/login``          inicia SSO (identify + guilds)
- ``GET  /auth/discord/callback``       conclui SSO e abre a sessão do painel
- ``GET  /auth/me`` / ``GET /api/me``   usuário logado (+ CSRF no /api/me)
- ``POST /auth/logout``                 encerra a sessão (exige CSRF)
- ``GET  /api/guilds``                  servidores administráveis do usuário
- ``GET  /api/guilds/<id>``             config + botões de cargo do servidor
- ``PUT  /api/guilds/<id>/config``      edita config (admin + CSRF)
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
- ``GET|POST|PUT|DELETE /api/admin/companies|categories|menus|subfeatures|
  application-users``                 CRUD do modelo empresa/token
- ``GET|POST /api/admin/access-tokens`` lista/emite token (texto puro 1x)
- ``DELETE /api/admin/access-tokens/<id>`` revoga token
- ``GET  /api/access/me``              SSO Discord + header
  ``X-Sophia-Access-Token``: valida, rola validade (7 dias) e devolve
  empresa/usuário/categorias/menus/funcionalidades liberadas
- ``GET  /api/admin/overview``          dashboard do time (só SOPHIA_ADMIN_USER_IDS)
- ``GET  /api/admin/events``            registro de eventos/auditoria (só time)
- ``GET  /healthz``                     saúde do processo
- ``GET  /metrics``                     métricas Prometheus (token opcional)
"""

from __future__ import annotations

import hmac
import secrets
import json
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
from ..sso.handlers import HttpResponse, begin_login_handler, me_handler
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
        self._sessions = session_store or PanelSessionStore()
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
        response = self._handle(method.upper(), path, query, headers, body)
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
            return self._with_security(begin_login_handler(self._sso))
        if method == "GET" and path == "/auth/discord/callback":
            return self._callback(query, headers)
        if method == "GET" and path == "/auth/me":
            return self._with_security(me_handler(self._sso, cookie_header=headers.get("cookie")))
        if method == "POST" and path == "/auth/logout":
            return self._logout(headers)
        if method == "GET" and path == "/api/me":
            return self._api_me(headers)
        if method == "GET" and path == "/api/access/me":
            session = self._require_session(headers)
            if isinstance(session, HttpResponse):
                return session
            access = self._panel.authenticate_access_token(
                headers.get("x-sophia-access-token", ""),
                discord_user_id=session.user_id)
            self._audit(headers, "access_token.used",
                        details={"token_id": access["token"]["id"],
                                 "company_id": access["company"]["id"]})
            return _json(200, {"access": access})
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
            read_cookie(headers.get("cookie"), SESSION_COOKIE_NAME)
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
                     "companies", "categories", "menus", "subfeatures",
                     "application-users", "access-tokens")):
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
        if path == "/api/admin/users" or path.startswith("/api/admin/users/"):
            return self._admin_users_routes(method, path, headers, body, actor)
        for kind in ("profiles", "permissions", "features"):
            if path == f"/api/admin/{kind}" or path.startswith(f"/api/admin/{kind}/"):
                return self._admin_rbac_routes(method, path, headers, body, actor, kind)
        if path == "/api/admin/access-tokens" or path.startswith(
                "/api/admin/access-tokens/"):
            return self._admin_token_routes(method, path, headers, body, actor)
        for kind in ("companies", "categories", "menus", "subfeatures",
                     "application-users"):
            if path == f"/api/admin/{kind}" or path.startswith(f"/api/admin/{kind}/"):
                return self._admin_access_routes(
                    method, path, headers, body, actor, kind)
        return _error(404, "Página não encontrada.")

    def _admin_access_routes(self, method, path, headers, body, actor, kind):
        singular = {"companies": "company", "categories": "category",
                    "menus": "menu", "subfeatures": "subfeature",
                    "application-users": "application_user"}[kind]
        if method == "GET" and path == f"/api/admin/{kind}":
            return _json(200, {kind.replace("-", "_"):
                               self._panel.list_access(kind)})
        csrf_error = self._check_csrf(actor[2], headers)
        if csrf_error:
            return csrf_error
        if method == "POST" and path == f"/api/admin/{kind}":
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            created = self._panel.create_access(kind, payload)
            self._panel.record_audit(f"admin.{singular}_created",
                                     actor_id=actor[0], actor_name=actor[1],
                                     details={"id": created["id"]})
            return _json(201, {singular: created})
        code = urllib.parse.unquote(path.removeprefix(f"/api/admin/{kind}/"))
        if code and "/" not in code and method in ("PUT", "DELETE"):
            if method == "DELETE":
                self._panel.delete_access(kind, code)
                self._panel.record_audit(f"admin.{singular}_deleted",
                                         actor_id=actor[0],
                                         actor_name=actor[1],
                                         details={"id": code})
                return _json(200, {"ok": True})
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            updated = self._panel.update_access(kind, code, payload)
            self._panel.record_audit(f"admin.{singular}_updated",
                                     actor_id=actor[0], actor_name=actor[1],
                                     details={"id": updated["id"]})
            return _json(200, {singular: updated})
        return _error(404, "Página não encontrada.")

    def _admin_token_routes(self, method, path, headers, body, actor):
        if method == "GET" and path == "/api/admin/access-tokens":
            return _json(200, {"access_tokens":
                               self._panel.list_access_tokens()})
        csrf_error = self._check_csrf(actor[2], headers)
        if csrf_error:
            return csrf_error
        if method == "POST" and path == "/api/admin/access-tokens":
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            issued = self._panel.issue_access_token(
                str(payload.get("user_id") or ""))
            # Auditoria sem o texto puro/hash do token.
            self._panel.record_audit(
                "admin.access_token_issued", actor_id=actor[0],
                actor_name=actor[1],
                details={"token_id": issued["token"]["id"],
                         "user_id": issued["token"]["user_id"],
                         "company_id": issued["token"]["company_id"]})
            return _json(201, issued)
        token_id = urllib.parse.unquote(
            path.removeprefix("/api/admin/access-tokens/"))
        if token_id and "/" not in token_id and method == "DELETE":
            revoked = self._panel.revoke_access_token(token_id)
            self._panel.record_audit("admin.access_token_revoked",
                                     actor_id=actor[0], actor_name=actor[1],
                                     details={"token_id": token_id})
            return _json(200, {"token": revoked})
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
            return _json(200, self._panel.get_guild(session.access_token, guild_id))
        if method == "GET" and len(parts) == 4 and parts[3] in ("channels", "roles"):
            if parts[3] == "channels":
                return _json(200, {
                    "channels": self._panel.list_channels(session.access_token, guild_id)
                })
            return _json(200, {
                "roles": self._panel.list_roles(session.access_token, guild_id)
            })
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
    def _callback(self, query, headers) -> HttpResponse:
        expected_state = read_cookie(headers.get("cookie"), STATE_COOKIE_NAME)
        try:
            result = self._sso.complete_login(
                code=(query.get("code") or [None])[0],
                state=(query.get("state") or [None])[0],
                expected_state=expected_state,
            )
        except OAuthError as exc:
            self._panel.record_audit("auth.login_failed",
                                     details={"error": str(exc)})
            return _json(400, {"error": str(exc)}, (self._sso.codec.clear_state_cookie(),))
        now = int(self._clock())
        expires_at = result.session.expires_at
        if result.access_token_expires_in > 0:
            expires_at = min(expires_at, now + result.access_token_expires_in)
        self._sessions.create(
            session_id=result.session.session_id,
            user_id=result.user.id,
            access_token=result.access_token,
            expires_at=expires_at,
        )
        self._panel.record_audit(
            "auth.login", actor_id=result.user.id,
            actor_name=result.user.username,
            details={"is_admin": self._panel.is_admin(result.user.id),
                     "profile": "admin" if self._panel.is_admin(result.user.id) else ""},
        )
        return HttpResponse(
            status=302,
            headers={"Location": "/", **_SECURITY_HEADERS},
            set_cookies=(
                self._sso.codec.session_cookie(result.session_token),
                self._sso.codec.clear_state_cookie(),
            ),
        )

    def _require_session(self, headers) -> PanelSession | HttpResponse:
        token = read_cookie(headers.get("cookie"), SESSION_COOKIE_NAME)
        try:
            session = self._sso.current_session(token)
        except InvalidSessionError:
            return _error(401, "Faça login com o Discord para continuar.")
        panel_session = self._sessions.get(session.session_id, now=int(self._clock()))
        if panel_session is None or panel_session.user_id != session.user.id:
            return _error(401, "Sessão encerrada. Faça login com o Discord de novo.")
        return panel_session

    def _api_me(self, headers) -> HttpResponse:
        session = self._require_session(headers)
        if isinstance(session, HttpResponse):
            return session
        user = self._sso.current_user_or_none(
            read_cookie(headers.get("cookie"), SESSION_COOKIE_NAME)
        )
        return _json(200, {
            "user": user.to_dict() if user else None,
            "csrf_token": session.csrf_token,
            "is_admin": self._panel.is_admin(session.user_id),
            "invite_url": self._panel.invite_url(),
        })

    def _logout(self, headers) -> HttpResponse:
        session = self._require_session(headers)
        if isinstance(session, HttpResponse):
            # Sem sessão válida, só limpa o cookie.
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
