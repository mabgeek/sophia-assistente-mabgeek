"""Testes do SSO com Discord: transporte falso, sem rede e sem segredo real."""

import json
import urllib.parse

import pytest

from mabgeek_discord.client import HttpRequest
from mabgeek_discord.sso import (
    InvalidSessionError,
    MissingSsoConfigError,
    OAuthError,
    SsoConfig,
    SsoService,
)
from mabgeek_discord.sso.handlers import (
    begin_login_handler,
    callback_handler,
    logout_handler,
    me_handler,
)

CONFIG = SsoConfig(
    client_id="client-id-de-teste",
    client_secret="client-secret-de-teste",
    redirect_uri="https://sophia.mabgeek.example/auth/discord/callback",
    session_secret="session-secret-de-teste",
)


class FakeTransport:
    def __init__(self):
        self.requests: list[HttpRequest] = []

    def __call__(self, request: HttpRequest) -> bytes:
        self.requests.append(request)
        if request.url.endswith("/oauth2/token"):
            return json.dumps(
                {"access_token": "access-token-de-teste", "token_type": "Bearer",
                 "expires_in": 604800, "scope": "identify"}
            ).encode()
        if request.url.endswith("/users/@me"):
            return json.dumps(
                {"id": "123", "username": "dohko", "global_name": "Dohko", "avatar": "abc"}
            ).encode()
        raise AssertionError(f"URL inesperada: {request.url}")


def make_service():
    transport = FakeTransport()
    return SsoService(CONFIG, transport=transport), transport


def test_config_from_env_requires_all_vars():
    with pytest.raises(MissingSsoConfigError) as exc:
        SsoConfig.from_env({"DISCORD_CLIENT_ID": "x"})
    assert "DISCORD_CLIENT_SECRET" in str(exc.value)


def test_config_from_env_defaults():
    config = SsoConfig.from_env(
        {
            "DISCORD_CLIENT_ID": "id",
            "DISCORD_CLIENT_SECRET": "secret",
            "DISCORD_REDIRECT_URI": "https://example/callback",
            "SOPHIA_SESSION_SECRET": "session",
        }
    )
    assert config.scopes == ("identify", "guilds") and config.cookie_secure is True
    assert "secret" not in repr(config)


def test_authorize_url_has_no_secret():
    service, _ = make_service()
    start = service.begin_login()
    params = urllib.parse.parse_qs(urllib.parse.urlparse(start.authorize_url).query)
    assert params["client_id"] == ["client-id-de-teste"]
    assert params["response_type"] == ["code"]
    assert params["scope"] == ["identify guilds"]
    assert params["redirect_uri"] == [CONFIG.redirect_uri]
    assert params["state"] == [start.state]
    assert "client-secret" not in start.authorize_url


def test_complete_login_exchanges_code_and_opens_session():
    service, transport = make_service()
    start = service.begin_login()
    result = service.complete_login(code="code-1", state=start.state, expected_state=start.state)
    assert result.user.username == "dohko"
    assert result.user.avatar_url.endswith("/avatars/123/abc.png")
    token_req, user_req = transport.requests
    assert token_req.method == "POST"
    form = urllib.parse.parse_qs(token_req.body.decode())
    assert form["grant_type"] == ["authorization_code"]
    assert form["code"] == ["code-1"]
    assert form["client_secret"] == ["client-secret-de-teste"]
    assert user_req.headers["Authorization"] == "Bearer access-token-de-teste"
    # Sessão válida e sem access token dentro dela.
    session = service.current_session(result.session_token)
    assert session.user.id == "123"
    assert "access-token" not in result.session_token


def test_complete_login_rejects_bad_state():
    service, transport = make_service()
    start = service.begin_login()
    with pytest.raises(OAuthError):
        service.complete_login(code="code-1", state="forjado", expected_state=start.state)
    assert transport.requests == []  # nem tenta trocar o code


def test_session_tampering_and_expiry():
    service, _ = make_service()
    start = service.begin_login()
    result = service.complete_login(code="c", state=start.state, expected_state=start.state)
    with pytest.raises(InvalidSessionError):
        service.codec.decode(result.session_token + "x")
    with pytest.raises(InvalidSessionError):
        service.codec.decode(result.session_token, now=result.session.expires_at + 1)


def test_handlers_login_callback_me_logout():
    service, _ = make_service()
    login = begin_login_handler(service)
    assert login.status == 302 and "discord.com/oauth2/authorize" in login.headers["Location"]
    state_cookie = login.set_cookies[0]
    assert "HttpOnly" in state_cookie and "SameSite=Lax" in state_cookie and "Secure" in state_cookie
    state = state_cookie.split("=", 1)[1].split(";")[0]

    callback = callback_handler(
        service, code="code-1", state=state, cookie_header=f"sophia_oauth_state={state}"
    )
    assert callback.status == 302
    session_cookie = callback.set_cookies[0]
    token = session_cookie.split("=", 1)[1].split(";")[0]

    me = me_handler(service, cookie_header=f"sophia_session={token}")
    assert me.status == 200 and json.loads(me.body)["user"]["username"] == "dohko"
    assert me_handler(service, cookie_header=None).status == 401
    assert "Max-Age=0" in logout_handler(service).set_cookies[0]
