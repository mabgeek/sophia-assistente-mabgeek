"""Área privada do time: dashboard, auditoria e autorização (sem rede)."""

import json
import urllib.parse

from mabgeek_discord.bot.audit import AuditEvent, JsonFileAuditEventRepository
from mabgeek_discord.bot.guilds import GuildConfigService, InMemoryGuildConfigRepository
from mabgeek_discord.bot.roles import JsonFileRoleBindingRepository
from mabgeek_discord.bot.storage import StorageConfig, create_repositories
from mabgeek_discord.client import DiscordClient, HttpRequest
from mabgeek_discord.panel import PanelApp, PanelConfig, PanelService, PanelSessionStore
from mabgeek_discord.sso import SsoConfig, SsoService

GUILD = 111111111111111111


class FakeTransport:
    def __call__(self, request: HttpRequest) -> bytes:
        auth = request.headers.get("Authorization", "")
        if request.url.endswith("/oauth2/token"):
            return json.dumps({"access_token": "access-token-de-teste",
                               "expires_in": 604800}).encode()
        if request.url.endswith("/users/@me/guilds") and auth.startswith("Bearer "):
            return json.dumps([{"id": str(GUILD), "name": "MAB GEEK",
                                "owner": True, "permissions": "0"}]).encode()
        if request.url.endswith("/users/@me/guilds"):
            return json.dumps([{"id": str(GUILD), "name": "MAB GEEK"}]).encode()
        if request.url.endswith("/users/@me"):
            return json.dumps({"id": "123456789012345678", "username": "dohko",
                               "global_name": "Dohko", "avatar": None}).encode()
        raise AssertionError(request.url)


def make_app(tmp_path, *, admin_ids=frozenset({"123456789012345678"})):
    config = PanelConfig(
        sso=SsoConfig(client_id="123456789012345678",
                      client_secret="client-secret-de-teste",
                      redirect_uri="http://localhost:8000/auth/discord/callback",
                      session_secret="session-secret-de-teste",
                      cookie_secure=False),
        bot_token="bot-token-de-teste",
        admin_user_ids=admin_ids,
        audit_events_file=str(tmp_path / "audit_events.json"),
    )
    transport = FakeTransport()
    sso = SsoService(config.sso, transport=transport)
    audit = JsonFileAuditEventRepository(tmp_path / "audit_events.json")
    service = PanelService(
        config, oauth_client=sso.oauth,
        bot_client=DiscordClient(config.bot_token, transport=transport),
        guild_service=GuildConfigService(InMemoryGuildConfigRepository()),
        role_repository=JsonFileRoleBindingRepository(tmp_path / "button_roles.json"),
        audit_repository=audit,
    )
    return PanelApp(sso_service=sso, panel_service=service,
                    session_store=PanelSessionStore()), audit


def login(app):
    start = app.handle("GET", "/auth/discord/login")
    params = urllib.parse.parse_qs(urllib.parse.urlparse(start.headers["Location"]).query)
    state = start.set_cookies[0].split("=", 1)[1].split(";")[0]
    callback = app.handle(
        "GET", f"/auth/discord/callback?code=code-1&state={urllib.parse.quote(state)}",
        {"Cookie": f"sophia_oauth_state={state}"})
    assert callback.status == 302
    cookie = callback.set_cookies[0].split(";", 1)[0]
    me = json.loads(app.handle("GET", "/api/me", {"Cookie": cookie}).body)
    return cookie, me


def test_admin_overview_and_events(tmp_path):
    app, audit = make_app(tmp_path)
    cookie, me = login(app)
    assert me["is_admin"] is True
    overview = app.handle("GET", "/api/admin/overview", {"Cookie": cookie})
    assert overview.status == 200
    data = json.loads(overview.body)
    assert data["services"]["panel"]["up"] is True
    assert data["services"]["bot"]["reachable"] is True
    assert data["services"]["storage"]["storage_backend"] == "json"
    assert data["guilds"][0]["id"] == str(GUILD)
    assert data["recent_events"][0]["action"] == "auth.login"
    # Mudança de config entra na auditoria persistida.
    changed = app.handle(
        "PUT", f"/api/guilds/{GUILD}/config",
        {"Cookie": cookie, "X-CSRF-Token": me["csrf_token"]},
        json.dumps({"prefix": "?"}).encode())
    assert changed.status == 200
    events = json.loads(app.handle(
        "GET", "/api/admin/events?action=guild.config_updated",
        {"Cookie": cookie}).body)["events"]
    assert len(events) == 1
    assert events[0]["actor_id"] == "123456789012345678"
    assert events[0]["guild_id"] == str(GUILD)
    assert audit.count() >= 2
    assert app.handle("GET", "/api/admin/events?limit=abc",
                      {"Cookie": cookie}).status == 400


def test_non_admin_gets_403_and_denial_is_audited(tmp_path):
    app, audit = make_app(tmp_path, admin_ids=frozenset({"999"}))
    cookie, me = login(app)
    assert me["is_admin"] is False
    assert app.handle("GET", "/api/admin/overview", {"Cookie": cookie}).status == 403
    assert app.handle("GET", "/api/admin/events", {"Cookie": cookie}).status == 403
    assert app.handle("GET", "/api/admin/overview").status == 401
    denied = audit.list_recent(action="admin.access_denied")
    assert len(denied) == 2
    # Visão pública continua funcionando para usuário comum.
    assert app.handle("GET", "/api/guilds", {"Cookie": cookie}).status == 200


def test_admin_ids_from_env_and_safe_summary():
    env = {
        "DISCORD_CLIENT_ID": "123456789012345678",
        "DISCORD_CLIENT_SECRET": "segredo",
        "DISCORD_REDIRECT_URI": "http://localhost:8000/auth/discord/callback",
        "SOPHIA_SESSION_SECRET": "sessao",
        "DISCORD_BOT_TOKEN": "token",
        "SOPHIA_ADMIN_USER_IDS": "123, 456;789",
    }
    config = PanelConfig.from_env(env)
    assert config.is_admin("456") and config.is_admin(789)
    assert not config.is_admin("000")
    summary = config.safe_summary()
    assert summary["admin_users_configured"] == 3
    assert "123" not in json.dumps(summary)


def test_audit_sanitizes_secrets_and_persists_in_sql(tmp_path):
    event = AuditEvent(action="teste", actor_id="1",
                       details={"bot_token": "nunca", "campo": "ok"})
    assert event.details == {"campo": "ok"}
    repositories = create_repositories(StorageConfig(
        backend="sql", database_url=f"sqlite:///{tmp_path}/sophia.db"))
    repositories.audit_events.append(event)
    repositories.audit_events.append(AuditEvent(action="outro", guild_id=GUILD))
    assert repositories.audit_events.count() == 2
    recent = repositories.audit_events.list_recent(guild_id=GUILD)
    assert [e.action for e in recent] == ["outro"]


def make_password_app(tmp_path):
    app, audit = make_app(tmp_path, admin_ids=frozenset())
    return app, audit


def test_admin_password_login_rbac_and_user_management(tmp_path):
    app, audit = make_password_app(tmp_path)
    service = app._panel
    service.create_admin_user("dohko", "senha-forte-123", created_by="teste",
                              profile="admin")
    service.create_admin_user("operador", "senha-forte-456", created_by="dohko",
                              profile="operator")
    # Senha errada e usuário inexistente: mesma resposta genérica.
    for payload in ({"username": "dohko", "password": "errada-errada"},
                    {"username": "ninguem", "password": "senha-forte-123"}):
        resp = app.handle("POST", "/api/admin/login",
                          body=json.dumps(payload).encode())
        assert resp.status == 401
    login_resp = app.handle("POST", "/api/admin/login", body=json.dumps(
        {"username": "operador", "password": "senha-forte-456"}).encode())
    assert login_resp.status == 200
    data = json.loads(login_resp.body)
    assert data["profile"] == "operator"
    assert "users.manage" not in data["permissions"]
    cookie = login_resp.set_cookies[0].split(";", 1)[0]
    assert "HttpOnly" in login_resp.set_cookies[0]
    # Operator vê dashboard/eventos, mas não gere usuários (RBAC).
    assert app.handle("GET", "/api/admin/overview", {"Cookie": cookie}).status == 200
    assert app.handle("GET", "/api/admin/events", {"Cookie": cookie}).status == 200
    assert app.handle("GET", "/api/admin/users", {"Cookie": cookie}).status == 403
    # Admin gere usuários; hash nunca aparece nas respostas.
    admin_login = app.handle("POST", "/api/admin/login", body=json.dumps(
        {"username": "dohko", "password": "senha-forte-123"}).encode())
    admin_cookie = admin_login.set_cookies[0].split(";", 1)[0]
    admin_csrf = json.loads(admin_login.body)["csrf_token"]
    created = app.handle("POST", "/api/admin/users",
                         {"Cookie": admin_cookie, "X-CSRF-Token": admin_csrf},
                         json.dumps({"username": "auditora",
                                     "password": "senha-forte-789",
                                     "profile": "auditor"}).encode())
    assert created.status == 201
    assert "password" not in created.body and "pbkdf2" not in created.body
    users = app.handle("GET", "/api/admin/users", {"Cookie": admin_cookie})
    assert "pbkdf2" not in users.body
    # Auditor só vê eventos.
    auditor_login = app.handle("POST", "/api/admin/login", body=json.dumps(
        {"username": "auditora", "password": "senha-forte-789"}).encode())
    auditor_cookie = auditor_login.set_cookies[0].split(";", 1)[0]
    assert app.handle("GET", "/api/admin/events",
                      {"Cookie": auditor_cookie}).status == 200
    assert app.handle("GET", "/api/admin/overview",
                      {"Cookie": auditor_cookie}).status == 403
    actions = [e.action for e in audit.list_recent(limit=50)]
    assert "admin.login" in actions and "admin.user_created" in actions
    assert "admin.permission_denied" in actions


def test_admin_password_never_plaintext_and_cli(tmp_path, monkeypatch):
    from mabgeek_discord.cli import main as cli_main
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SOPHIA_ADMIN_NEW_PASSWORD", "senha-forte-cli-1")
    assert cli_main(["panel-admin", "create", "dohko", "--profile", "admin"]) == 0
    saved = (tmp_path / "admin_users.json").read_text(encoding="utf-8")
    assert "senha-forte-cli-1" not in saved and "pbkdf2_sha256" in saved
    assert cli_main(["panel-admin", "list"]) == 0
