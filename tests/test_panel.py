"""Testes do painel de administração: transporte falso, sem rede/segredo real."""

import json
import threading
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from mabgeek_discord.bot.guilds import (
    GuildConfigService,
    InMemoryGuildConfigRepository,
    JsonFileGuildConfigRepository,
)
from mabgeek_discord.bot.registry import (
    JsonDiscordUserRepository,
    JsonPanelSessionRepository,
    JsonPanelStateRepository,
)
from mabgeek_discord.bot.roles import (
    JsonFileRoleBindingRepository,
    RoleBinding,
    RoleToggleService,
    UnknownCustomIdError,
)
from mabgeek_discord.bot.service import SophiaBotService
from mabgeek_discord.cli import main as cli_main
from mabgeek_discord.client import DiscordClient, HttpRequest, MissingTokenError
from mabgeek_discord.panel import PanelApp, PanelConfig, PanelService, PanelSessionStore
from mabgeek_discord.panel.server import build_app, make_handler
from mabgeek_discord.sso import SsoConfig, SsoService, UserGuild

CLIENT_ID = "123456789012345678"
GUILD_OWNER = 111111111111111111
GUILD_ADMIN = 222222222222222222
GUILD_ABSENT = 333333333333333333
GUILD_MEMBER = 444444444444444444

CONFIG = PanelConfig(
    sso=SsoConfig(
        client_id=CLIENT_ID,
        client_secret="client-secret-de-teste",
        redirect_uri="http://localhost:8000/auth/discord/callback",
        session_secret="session-secret-de-teste",
        cookie_secure=False,
    ),
    bot_token="bot-token-de-teste",
)


class FakeTransport:
    """Discord falso: OAuth2 (Bearer) + servidores do bot (Bot), sem rede."""

    def __init__(self):
        self.requests: list[HttpRequest] = []

    def __call__(self, request: HttpRequest) -> bytes:
        self.requests.append(request)
        auth = request.headers.get("Authorization", "")
        if request.url.endswith("/oauth2/token"):
            return json.dumps(
                {"access_token": "access-token-de-teste", "token_type": "Bearer",
                 "expires_in": 604800, "refresh_token": "refresh-token-de-teste",
                 "scope": "identify guilds"}
            ).encode()
        if request.url.endswith("/users/@me/guilds") and auth.startswith("Bearer "):
            return json.dumps([
                {"id": str(GUILD_OWNER), "name": "MAB GEEK", "icon": "abc",
                 "owner": True, "permissions": "0"},
                {"id": str(GUILD_ADMIN), "name": "Servidor Admin", "icon": None,
                 "owner": False, "permissions": str(1 << 3)},  # Administrator
                {"id": str(GUILD_ABSENT), "name": "Sem Sophia", "icon": None,
                 "owner": False, "permissions": str(1 << 5)},  # Manage Guild
                {"id": str(GUILD_MEMBER), "name": "Só Membro", "icon": None,
                 "owner": False, "permissions": "0"},
            ]).encode()
        if request.url.endswith("/users/@me/guilds") and auth.startswith("Bot "):
            return json.dumps([
                {"id": str(GUILD_OWNER), "name": "MAB GEEK"},
                {"id": str(GUILD_ADMIN), "name": "Servidor Admin"},
                {"id": str(GUILD_MEMBER), "name": "Só Membro"},
            ]).encode()
        if request.url.endswith("/users/@me"):
            return json.dumps(
                {"id": "123456789012345678", "username": "dohko", "global_name": "Dohko", "avatar": None}
            ).encode()
        raise AssertionError(f"URL inesperada: {request.url} auth={auth[:6]}")


def make_app(tmp_path, config=CONFIG):
    transport = FakeTransport()
    guild_file = tmp_path / "guild_configs.json"
    roles_file = tmp_path / "button_roles.json"
    sso = SsoService(config.sso, transport=transport)
    service = PanelService(
        config,
        oauth_client=sso.oauth,
        bot_client=DiscordClient(CONFIG.bot_token, transport=transport),
        guild_service=GuildConfigService(JsonFileGuildConfigRepository(guild_file)),
        role_repository=JsonFileRoleBindingRepository(roles_file),
        state_repository=JsonPanelStateRepository(tmp_path / "registry.json"),
    )
    registry_file = tmp_path / "registry.json"
    app = PanelApp(
        sso_service=sso, panel_service=service,
        session_store=PanelSessionStore(
            JsonPanelSessionRepository(registry_file),
            secret=CONFIG.sso.session_secret,
            ttl_seconds=config.sso.session_ttl_seconds,
            user_repository=JsonDiscordUserRepository(registry_file),
        ),
    )
    return app, transport, guild_file, roles_file


def login(app):
    """Login completo via handlers; devolve (cookie_header, csrf_token)."""
    start = app.handle("GET", "/auth/discord/login")
    assert start.status == 302
    params = urllib.parse.parse_qs(urllib.parse.urlparse(start.headers["Location"]).query)
    assert params["scope"] == ["identify guilds"]
    state = start.set_cookies[0].split("=", 1)[1].split(";")[0]
    callback = app.handle(
        "GET",
        f"/auth/discord/callback?code=code-1&state={urllib.parse.quote(state)}",
        {"Cookie": f"sophia_oauth_state={state}"},
    )
    assert callback.status == 302 and callback.headers["Location"] == "/"
    session = callback.set_cookies[0].split(";", 1)[0]
    assert "access-token" not in session and "bot-token" not in session
    me = app.handle("GET", "/api/me", {"Cookie": session})
    assert me.status == 200
    body = json.loads(me.body)
    assert body["user"]["username"] == "dohko"
    assert "access-token" not in me.body and "bot-token" not in me.body
    assert "client-secret" not in me.body
    return session, body["csrf_token"]


def test_panel_config_from_env_and_safe_summary():
    env = {
        "DISCORD_CLIENT_ID": CLIENT_ID,
        "DISCORD_CLIENT_SECRET": "segredo",
        "DISCORD_REDIRECT_URI": "http://localhost:8000/auth/discord/callback",
        "SOPHIA_SESSION_SECRET": "sessao",
        "DISCORD_OAUTH_SCOPES": "identify",  # painel força identify+guilds
    }
    with pytest.raises(MissingTokenError):
        PanelConfig.from_env(env)
    config = PanelConfig.from_env({**env, "DISCORD_BOT_TOKEN": "token-do-bot"})
    assert config.sso.scopes == ("identify", "guilds")
    summary = json.dumps(config.safe_summary())
    assert "token-do-bot" not in summary and "segredo" not in summary
    assert "token-do-bot" not in repr(config)


def test_user_guild_can_manage_bits():
    assert UserGuild(id="1", name="a", owner=True).can_manage
    assert UserGuild(id="1", name="a", permissions=1 << 3).can_manage
    assert UserGuild(id="1", name="a", permissions=1 << 5).can_manage
    assert not UserGuild(id="1", name="a", permissions=1 << 11).can_manage


def test_static_login_page_and_security_headers(tmp_path):
    app, *_ = make_app(tmp_path)
    page = app.handle("GET", "/")
    assert page.status == 200 and "Entrar com o Discord" in page.body
    assert "frame-ancestors 'none'" in page.headers["Content-Security-Policy"]
    assert page.headers["X-Content-Type-Options"] == "nosniff"
    assert app.handle("GET", "/static/app.js").status == 200
    assert app.handle("GET", "/healthz").status == 200
    assert app.handle("GET", "/api/guilds").status == 401
    assert app.handle("GET", "/api/me").status == 401


def test_list_guilds_intersects_admin_and_sophia_presence(tmp_path):
    app, *_ = make_app(tmp_path)
    cookie, _csrf = login(app)
    response = app.handle("GET", "/api/guilds", {"Cookie": cookie})
    assert response.status == 200
    data = json.loads(response.body)
    guilds = {g["id"]: g for g in data["guilds"]}
    # Só administráveis; "Só Membro" fora mesmo com a Sophia presente.
    assert set(guilds) == {str(GUILD_OWNER), str(GUILD_ADMIN), str(GUILD_ABSENT)}
    assert guilds[str(GUILD_OWNER)]["sophia_present"] is True
    assert guilds[str(GUILD_OWNER)]["config"]["prefix"] == "!"
    assert guilds[str(GUILD_ABSENT)]["sophia_present"] is False
    assert guilds[str(GUILD_ABSENT)]["config"] is None
    assert CLIENT_ID in data["invite_url"] and "bot-token" not in data["invite_url"]
    # Com a Sophia primeiro.
    assert data["guilds"][-1]["id"] == str(GUILD_ABSENT)


def test_get_guild_detail_and_forbidden_cases(tmp_path):
    app, *_ = make_app(tmp_path)
    cookie, _csrf = login(app)
    detail = app.handle("GET", f"/api/guilds/{GUILD_OWNER}", {"Cookie": cookie})
    assert detail.status == 200
    data = json.loads(detail.body)
    assert data["config"]["guild_id"] == GUILD_OWNER
    assert data["button_role_bindings"] == []
    assert data["presence"]  # presença global, somente leitura
    # Sem permissão de admin e sem a Sophia: 403 nos dois casos.
    assert app.handle("GET", f"/api/guilds/{GUILD_MEMBER}", {"Cookie": cookie}).status == 403
    assert app.handle("GET", f"/api/guilds/{GUILD_ABSENT}", {"Cookie": cookie}).status == 403
    assert app.handle("GET", "/api/guilds/abc", {"Cookie": cookie}).status == 400


def test_update_config_requires_csrf_and_persists_for_bot(tmp_path):
    app, _transport, guild_file, _roles = make_app(tmp_path)
    cookie, csrf = login(app)
    payload = json.dumps({
        "prefix": "?", "mention_message": "Oi! Use ?help",
        "commands_enabled": True, "welcome_enabled": False,
    }).encode()
    sem_csrf = app.handle("PUT", f"/api/guilds/{GUILD_OWNER}/config",
                          {"Cookie": cookie}, payload)
    assert sem_csrf.status == 403
    ok = app.handle("PUT", f"/api/guilds/{GUILD_OWNER}/config",
                    {"Cookie": cookie, "X-CSRF-Token": csrf}, payload)
    assert ok.status == 200
    assert json.loads(ok.body)["config"]["prefix"] == "?"
    # Persistiu no JSON compartilhado e o bot (outro processo) enxerga.
    saved = json.loads(guild_file.read_text(encoding="utf-8"))
    assert saved[str(GUILD_OWNER)]["mention_message"] == "Oi! Use ?help"
    bot = SophiaBotService(
        guild_service=GuildConfigService(JsonFileGuildConfigRepository(guild_file))
    )
    from mabgeek_discord.bot.domain import IncomingMessage

    # Anti-spam: sem canal de menção configurado, menção não responde.
    assert bot.handle_message(
        IncomingMessage(content="<@1>", author_is_bot=False, mentions_bot=True,
                        guild_id=GUILD_OWNER, guild_name="MAB GEEK",
                        channel_id=999)
    ) is None
    ok = app.handle("PUT", f"/api/guilds/{GUILD_OWNER}/config",
                    {"Cookie": cookie, "X-CSRF-Token": csrf},
                    json.dumps({"mention_channel_id": "999"}).encode())
    assert ok.status == 200
    reply = bot.handle_message(
        IncomingMessage(content="<@1>", author_is_bot=False, mentions_bot=True,
                        guild_id=GUILD_OWNER, guild_name="MAB GEEK",
                        channel_id=999)
    )
    assert reply is not None and reply.text == "Oi! Use ?help"
    # Em outro canal, silêncio de novo.
    assert bot.handle_message(
        IncomingMessage(content="<@1>", author_is_bot=False, mentions_bot=True,
                        guild_id=GUILD_OWNER, guild_name="MAB GEEK",
                        channel_id=888)
    ) is None
    # Validações: campo desconhecido, tipo errado, prefixo inválido.
    for bad in ({"active": False}, {"commands_enabled": "sim"}, {"prefix": "muito-longo"}):
        response = app.handle("PUT", f"/api/guilds/{GUILD_OWNER}/config",
                              {"Cookie": cookie, "X-CSRF-Token": csrf},
                              json.dumps(bad).encode())
        assert response.status == 400, bad
    # Admin de outro servidor não edita onde não é admin.
    response = app.handle("PUT", f"/api/guilds/{GUILD_MEMBER}/config",
                          {"Cookie": cookie, "X-CSRF-Token": csrf}, payload)
    assert response.status == 403


def test_replace_button_role_bindings(tmp_path):
    app, _transport, _guilds, roles_file = make_app(tmp_path)
    cookie, csrf = login(app)
    headers = {"Cookie": cookie, "X-CSRF-Token": csrf}
    payload = json.dumps({"bindings": [
        {"slug": "gamer", "role_id": "555555555555555555", "label": "Gamer"},
        {"custom_id": "sophia:role:dev", "role_id": 666666666666666666, "label": "Dev"},
    ]}).encode()
    ok = app.handle("PUT", f"/api/guilds/{GUILD_OWNER}/button-roles", headers, payload)
    assert ok.status == 200
    bindings = json.loads(ok.body)["button_role_bindings"]
    assert [b["slug"] for b in bindings] == ["dev", "gamer"]
    assert bindings[0]["role_id"] == "666666666666666666"  # snowflake como texto
    saved = json.loads(roles_file.read_text(encoding="utf-8"))
    assert {item["guild_id"] for item in saved} == {GUILD_OWNER}
    # Slug já usado neste servidor não pode ir para outro servidor.
    conflict = app.handle(
        "PUT", f"/api/guilds/{GUILD_ADMIN}/button-roles", headers,
        json.dumps({"bindings": [{"slug": "gamer", "role_id": "777777777777777777"}]}).encode(),
    )
    assert conflict.status == 400
    # Inválidos: slug e role_id.
    for bad in ({"bindings": [{"slug": "Gamer!", "role_id": "1"}]},
                {"bindings": [{"slug": "ok", "role_id": "abc"}]},
                {"bindings": [{"slug": "ok", "role_id": "1"},
                              {"slug": "ok", "role_id": "2"}]}):
        response = app.handle("PUT", f"/api/guilds/{GUILD_OWNER}/button-roles",
                              headers, json.dumps(bad).encode())
        assert response.status == 400, bad
    # Lista vazia remove os botões do servidor.
    empty = app.handle("PUT", f"/api/guilds/{GUILD_OWNER}/button-roles",
                       headers, b'{"bindings": []}')
    assert json.loads(empty.body)["button_role_bindings"] == []


def test_button_role_toggle_respects_guild(tmp_path):
    repository = JsonFileRoleBindingRepository(tmp_path / "button_roles.json")
    repository.save(RoleBinding("sophia:role:gamer", 555, "Gamer", guild_id=GUILD_OWNER))
    service = RoleToggleService(repository)
    assert service.toggle("sophia:role:gamer", [], guild_id=GUILD_OWNER).role_id == 555
    with pytest.raises(UnknownCustomIdError):
        service.toggle("sophia:role:gamer", [], guild_id=GUILD_ADMIN)


def test_repositories_reload_shared_files(tmp_path):
    guild_file = tmp_path / "guild_configs.json"
    panel_side = GuildConfigService(JsonFileGuildConfigRepository(guild_file))
    bot_side = GuildConfigService(JsonFileGuildConfigRepository(guild_file))
    bot_side.get_or_create(GUILD_OWNER, "MAB GEEK")
    panel_side.update(GUILD_OWNER, "MAB GEEK", prefix="s!")
    assert bot_side.get_or_create(GUILD_OWNER).prefix == "s!"

    roles_file = tmp_path / "button_roles.json"
    panel_roles = JsonFileRoleBindingRepository(roles_file)
    bot_roles = JsonFileRoleBindingRepository(roles_file)
    panel_roles.save(RoleBinding("sophia:role:dev", 666, "Dev", guild_id=GUILD_OWNER))
    assert bot_roles.get("sophia:role:dev").role_id == 666
    assert panel_roles.delete("sophia:role:dev") is True
    assert bot_roles.get("sophia:role:dev") is None


def test_logout_and_session_restart(tmp_path):
    app, *_ = make_app(tmp_path)
    cookie, csrf = login(app)
    sem_csrf = app.handle("POST", "/auth/logout", {"Cookie": cookie})
    assert sem_csrf.status == 403
    ok = app.handle("POST", "/auth/logout", {"Cookie": cookie, "X-CSRF-Token": csrf})
    assert ok.status == 200 and "Max-Age=0" in ok.set_cookies[0]
    assert app.handle("GET", "/api/me", {"Cookie": cookie}).status == 401

    # Reiniciar o painel NÃO encerra a sessão: ela é persistente no
    # servidor (registry.json) e o mesmo cookie/CSRF continua válido.
    cookie2, csrf2 = login(app)
    app2, *_ = make_app(tmp_path)
    me2 = app2.handle("GET", "/api/me", {"Cookie": cookie2})
    assert me2.status == 200
    assert json.loads(me2.body)["csrf_token"] == csrf2
    assert json.loads(me2.body)["session"]["persistent"] is True


def test_panel_cli_check(monkeypatch, capsys):
    env = {
        "DISCORD_CLIENT_ID": CLIENT_ID,
        "DISCORD_CLIENT_SECRET": "segredo-de-teste",
        "DISCORD_REDIRECT_URI": "http://localhost:8000/auth/discord/callback",
        "SOPHIA_SESSION_SECRET": "sessao-de-teste",
        "DISCORD_BOT_TOKEN": "token-de-teste",
    }
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert cli_main(["panel", "--check"]) == 0
    out = capsys.readouterr().out
    assert "config-ok" in out and "token-de-teste" not in out
    assert "segredo-de-teste" not in out
    monkeypatch.delenv("DISCORD_CLIENT_SECRET")
    assert cli_main(["panel", "--check"]) == 1


def test_http_server_smoke(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = PanelConfig(
        sso=CONFIG.sso, bot_token=CONFIG.bot_token,
        guild_configs_file=str(tmp_path / "guild_configs.json"),
        button_roles_file=str(tmp_path / "button_roles.json"),
        registry_file=str(tmp_path / "registry.json"),
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(build_app(config)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5) as resp:
            assert json.loads(resp.read()) == {"ok": True}
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
            assert "Painel de administração" in resp.read().decode("utf-8")
    finally:
        server.shutdown()
        server.server_close()


def test_in_memory_guild_repository_still_works():
    service = GuildConfigService(InMemoryGuildConfigRepository())
    updated = service.update(GUILD_OWNER, "MAB GEEK", prefix="?", mention_message="oi")
    assert updated.prefix == "?" and updated.mention_message == "oi"
    with pytest.raises(ValueError):
        service.update(GUILD_OWNER, active=False)


def test_login_host_alternativo_usa_redirect_do_mesmo_host(tmp_path):
    """Regressão DEV: login nip.io HTTPS, callback não pode cair no ELB.

    O cookie de state é host-only; authorize, callback e troca do code
    precisam usar o redirect do host onde o login começou.
    """
    config = PanelConfig(
        sso=SsoConfig(
            client_id=CLIENT_ID,
            client_secret="client-secret-de-teste",
            redirect_uri=(
                "http://sophia-gateway.example.elb.amazonaws.com:8082"
                "/auth/discord/callback"
            ),
            redirect_uris=(
                "https://dev.example.nip.io/auth/discord/callback",
            ),
            session_secret="session-secret-de-teste",
        ),
        bot_token="bot-token-de-teste",
    )
    app, transport, _guild_file, _roles_file = make_app(tmp_path, config)
    headers = {
        "Host": "dev.example.nip.io",
        "X-Forwarded-Host": "dev.example.nip.io",
        "X-Forwarded-Proto": "https",
    }
    start = app.handle("GET", "/auth/discord/login", headers)
    assert start.status == 302
    params = urllib.parse.parse_qs(
        urllib.parse.urlparse(start.headers["Location"]).query
    )
    assert params["redirect_uri"] == [
        "https://dev.example.nip.io/auth/discord/callback"
    ]
    assert "Secure" in start.set_cookies[0]
    state = start.set_cookies[0].split("=", 1)[1].split(";")[0]
    callback = app.handle(
        "GET",
        f"/auth/discord/callback?code=code-1&state={urllib.parse.quote(state)}",
        {**headers, "Cookie": f"sophia_oauth_state={state}"},
    )
    assert callback.status == 302 and callback.headers["Location"] == "/"
    assert "Secure" in callback.set_cookies[0]
    token_req = next(
        r for r in transport.requests if r.url.endswith("/oauth2/token")
    )
    form = urllib.parse.parse_qs(token_req.body.decode())
    assert form["redirect_uri"] == [
        "https://dev.example.nip.io/auth/discord/callback"
    ]


def test_login_host_fora_da_allowlist_vai_para_host_canonico(tmp_path):
    """Sem redirect cadastrado p/ o host, login recomeça no host canônico.

    É o comportamento que destrava o DEV atual (nip.io sem cadastro):
    nenhum cookie de state é gravado no host errado.
    """
    app, _transport, _guild_file, _roles_file = make_app(tmp_path)
    start = app.handle(
        "GET", "/auth/discord/login",
        {"Host": "dev.example.nip.io", "X-Forwarded-Proto": "https"},
    )
    assert start.status == 302
    assert start.headers["Location"] == (
        "http://localhost:8000/auth/discord/login"
    )
    assert start.set_cookies == ()
