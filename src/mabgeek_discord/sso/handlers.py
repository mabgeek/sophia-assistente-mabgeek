"""Handlers HTTP agnósticos de framework para plugar no painel web.

Cada handler recebe parâmetros simples e devolve ``HttpResponse``; o servidor
(WSGI/ASGI/framework futuro) só traduz request/response. Rotas sugeridas:

- GET  /auth/discord/login     -> begin_login_handler
- GET  /auth/discord/callback  -> callback_handler (code, state, cookies)
- GET  /auth/me                -> me_handler (cookie de sessão)
- POST /auth/logout            -> logout_handler
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .config import SESSION_COOKIE_NAME, STATE_COOKIE_NAME
from .oauth import OAuthError
from .service import SsoService
from .session import read_cookie


@dataclass(frozen=True)
class HttpResponse:
    status: int
    headers: dict[str, str] = field(default_factory=dict)
    body: str = ""
    set_cookies: tuple[str, ...] = ()


def _json_response(status: int, payload: dict, cookies: tuple[str, ...] = ()) -> HttpResponse:
    return HttpResponse(
        status=status,
        headers={"Content-Type": "application/json; charset=utf-8"},
        body=json.dumps(payload, ensure_ascii=False),
        set_cookies=cookies,
    )


def begin_login_handler(
    service: SsoService, redirect_uri: str | None = None
) -> HttpResponse:
    start = service.begin_login(redirect_uri)
    return HttpResponse(
        status=302,
        headers={"Location": start.authorize_url},
        set_cookies=(
            service.codec.state_cookie(start.state, secure=start.cookie_secure),
        ),
    )


def _auth_error_redirect(reason: str, secure: bool, service: SsoService) -> HttpResponse:
    """Volta para a home (login) com motivo seguro, nunca JSON cru."""
    return HttpResponse(
        status=302,
        headers={"Location": f"/?auth_error={reason}"},
        set_cookies=(service.codec.clear_state_cookie(secure=secure),),
    )


def callback_handler(
    service: SsoService,
    *,
    code: str | None,
    state: str | None,
    cookie_header: str | None,
    success_redirect: str = "/",
    redirect_uri: str | None = None,
    error: str | None = None,
) -> HttpResponse:
    expected_state = read_cookie(cookie_header, STATE_COOKIE_NAME)
    secure = service.config.cookie_secure_for(redirect_uri)
    if error or not code:
        reason = "cancelled" if error == "access_denied" else "missing_code"
        return _auth_error_redirect(reason, secure, service)
    try:
        result = service.complete_login(
            code=code, state=state, expected_state=expected_state,
            redirect_uri=redirect_uri,
        )
    except OAuthError:
        return _auth_error_redirect("login_failed", secure, service)
    return HttpResponse(
        status=302,
        headers={"Location": success_redirect},
        set_cookies=(
            service.codec.session_cookie(result.session_token, secure=secure),
            service.codec.clear_state_cookie(secure=secure),
        ),
    )


def me_handler(service: SsoService, *, cookie_header: str | None) -> HttpResponse:
    user = service.current_user_or_none(read_cookie(cookie_header, SESSION_COOKIE_NAME))
    if user is None:
        return _json_response(401, {"error": "Não autenticado."})
    return _json_response(200, {"user": user.to_dict()})


def logout_handler(service: SsoService) -> HttpResponse:
    return _json_response(200, {"ok": True}, (service.codec.clear_session_cookie(),))
