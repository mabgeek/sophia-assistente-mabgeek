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
- ``GET  /healthz``                     saúde do processo
- ``GET  /metrics``                     métricas Prometheus (token opcional)
"""

from __future__ import annotations

import hmac
import json
import time
import urllib.parse
from collections.abc import Callable
from pathlib import Path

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
            return self._dispatch(method, path, query, headers, body)
        except PanelValidationError as exc:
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
        if method == "GET" and path == "/api/guilds":
            session = self._require_session(headers)
            if isinstance(session, HttpResponse):
                return session
            guilds = self._panel.list_guilds(session.access_token)
            return _json(200, {
                "guilds": [g.to_dict() for g in guilds],
                "invite_url": self._panel.invite_url(),
            })
        parts = [part for part in path.split("/") if part]
        if len(parts) >= 3 and parts[0] == "api" and parts[1] == "guilds":
            return self._guild_routes(method, parts, headers, body)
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
                return _json(200, {"config": config.to_dict()})
            bindings = validate_bindings_update(payload, guild_id)
            saved = self._panel.replace_bindings(session.access_token, guild_id, bindings)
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
            return _json(201, {"reaction_role_panel": saved.to_dict()})
        if len(parts) == 5 and method in ("PUT", "DELETE"):
            panel_id = parts[4]
            if method == "DELETE":
                self._panel.delete_reaction_panel(
                    session.access_token, guild_id, panel_id
                )
                return _json(200, {"ok": True})
            payload = self._json_body(body)
            if isinstance(payload, HttpResponse):
                return payload
            panel = validate_reaction_panel_payload(payload, guild_id, panel_id)
            saved = self._panel.update_reaction_panel(
                session.access_token, guild_id, panel
            )
            return _json(200, {"reaction_role_panel": saved.to_dict()})
        if method == "POST" and len(parts) == 6 and parts[5] == "publish":
            panel = self._panel.publish_reaction_panel(
                session.access_token, guild_id, parts[4]
            )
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
