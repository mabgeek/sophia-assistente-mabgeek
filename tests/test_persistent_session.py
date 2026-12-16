"""Sessão persistente/rolante + estado do usuário (breadcrumb/preferências).

Cobre: login SSO identify+guilds, sessão no servidor sobrevivendo a
reinício, validade rolante de 7 dias, refresh automático do access token,
expiração perdendo acesso sem apagar configurações/estado, CSRF e RBAC
por guild_id, e restauração de servidor/módulo/breadcrumb/tema/idioma.
Transporte falso, sem rede e sem segredo real.
"""

import json
import urllib.parse

import pytest

from mabgeek_discord.bot.guilds import GuildConfigService, JsonFileGuildConfigRepository
from mabgeek_discord.bot.registry import (
    InMemoryPanelSessionRepository,
    JsonDiscordUserRepository,
    JsonPanelSessionRepository,
    JsonPanelStateRepository,
)
from mabgeek_discord.bot.roles import JsonFileRoleBindingRepository
from mabgeek_discord.client import DiscordAPIError, HttpRequest
from mabgeek_discord.panel import PanelApp, PanelConfig, PanelService, PanelSessionStore
from mabgeek_discord.sso import SsoConfig, SsoService

DAY = 24 * 60 * 60
TTL = 7 * DAY
GUILD = 111111111111111111
GUILD_MEMBER = 444444444444444444
USER_ID = "123456789012345678"

CONFIG = PanelConfig(
    sso=SsoConfig(
        client_id="123456789012345678",
        client_secret="client-secret-de-teste",
        redirect_uri="http://localhost:8000/auth/discord/callback",
        session_secret="session-secret-de-teste",
        cookie_secure=False,
    ),
    bot_token="bot-token-de-teste",
)


class Clock:
    def __init__(self, now=1_800_000_000):
        self.now = now

    def __call__(self):
        return float(self.now)

    def advance(self, seconds):
        self.now += seconds


class FakeTransport:
    """Discord falso com refresh rotativo e expiração curta do access token."""

    def __init__(self, *, access_expires_in=3600, refresh_fails=False):
        self.requests: list[HttpRequest] = []
        self.access_expires_in = access_expires_in
        self.refresh_fails = refresh_fails
        self.generation = 0
        self.refresh_grants: list[str] = []

    def __call__(self, request: HttpRequest) -> bytes:
        self.requests.append(request)
        auth = request.headers.get("Authorization", "")
        if request.url.endswith("/oauth2/token"):
            form = urllib.parse.parse_qs(request.body.decode())
            if form["grant_type"] == ["refresh_token"]:
                self.refresh_grants.append(form["refresh_token"][0])
                if self.refresh_fails:
                    raise DiscordAPIError(400, '{"error":"invalid_grant"}')
            self.generation += 1
            return json.dumps({
                "access_token": f"access-token-{self.generation}",
                "refresh_token": f"refresh-token-{self.generation}",
                "token_type": "Bearer",
                "expires_in": self.access_expires_in,
                "scope": "identify guilds",
            }).encode()
        if request.url.endswith("/users/@me/guilds") and auth.startswith("Bearer "):
            return json.dumps([
                {"id": str(GUILD), "name": "MAB GEEK", "icon": None,
                 "owner": True, "permissions": "0"},
                {"id": str(GUILD_MEMBER), "name": "Só Membro", "icon": None,
                 "owner": False, "permissions": "0"},
            ]).encode()
        if request.url.endswith("/users/@me/guilds") and auth.startswith("Bot "):
            return json.dumps([
                {"id": str(GUILD), "name": "MAB GEEK"},
                {"id": str(GUILD_MEMBER), "name": "Só Membro"},
            ]).encode()
        if request.url.endswith("/users/@me"):
            return json.dumps({
                "id": USER_ID, "username": "dohko", "global_name": "Dohko",
                "avatar": None,
            }).encode()
        raise AssertionError(f"URL inesperada: {request.url} auth={auth[:6]}")


def make_app(tmp_path, clock, transport=None):
    transport = transport or FakeTransport()
    registry = tmp_path / "registry.json"
    sso = SsoService(CONFIG.sso, transport=transport)
    service = PanelService(
        CONFIG,
        oauth_client=sso.oauth,
        bot_client=__import__(
            "mabgeek_discord.client", fromlist=["DiscordClient"]
        ).DiscordClient(CONFIG.bot_token, transport=transport),
        guild_service=GuildConfigService(
            JsonFileGuildConfigRepository(tmp_path / "guild_configs.json")
        ),
        role_repository=JsonFileRoleBindingRepository(tmp_path / "button_roles.json"),
        state_repository=JsonPanelStateRepository(registry),
        clock=clock,
    )
    app = PanelApp(
        sso_service=sso,
        panel_service=service,
        session_store=PanelSessionStore(
            JsonPanelSessionRepository(registry),
            secret=CONFIG.sso.session_secret,
            ttl_seconds=TTL,
            user_repository=JsonDiscordUserRepository(registry),
        ),
        clock=clock,
    )
    return app, transport


def login(app):
    start = app.handle("GET", "/auth/discord/login")
    params = urllib.parse.parse_qs(urllib.parse.urlparse(start.headers["Location"]).query)
    assert params["scope"] == ["identify guilds"]  # nunca bot no login
    state = start.set_cookies[0].split("=", 1)[1].split(";")[0]
    callback = app.handle(
        "GET",
        f"/auth/discord/callback?code=code-1&state={urllib.parse.quote(state)}",
        {"Cookie": f"sophia_oauth_state={state}"},
    )
    assert callback.status == 302
    cookie = callback.set_cookies[0].split(";", 1)[0]
    me = app.handle("GET", "/api/me", {"Cookie": cookie})
    assert me.status == 200
    return cookie, json.loads(me.body)["csrf_token"]


def renewed_cookie(response, fallback):
    for cookie in response.set_cookies:
        if cookie.startswith("sophia_session=") and "Max-Age=0" not in cookie:
            return cookie.split(";", 1)[0]
    return fallback


def test_sessao_persistente_sobrevive_reinicio_sem_token_em_texto_puro(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock)
    cookie, csrf = login(app)

    registry_text = (tmp_path / "registry.json").read_text(encoding="utf-8")
    assert "access-token-1" not in registry_text
    assert "refresh-token-1" not in registry_text
    assert csrf not in registry_text
    assert cookie.split("=", 1)[1] not in registry_text
    data = json.loads(registry_text)
    assert len(data["panel_sessions"]) == 1
    record = next(iter(data["panel_sessions"].values()))
    assert record["access_token_ciphertext"].startswith("v1.")
    assert record["refresh_token_ciphertext"].startswith("v1.")
    assert data["users"][USER_ID]["username"] == "dohko"

    # Reinício do painel: novo processo/objetos, mesmo backend.
    app2, _ = make_app(tmp_path, clock)
    me = app2.handle("GET", "/api/me", {"Cookie": cookie})
    assert me.status == 200
    body = json.loads(me.body)
    assert body["csrf_token"] == csrf
    assert body["session"]["persistent"] is True
    assert body["session"]["expires_at"] == clock.now + TTL
    assert app2.handle("GET", "/auth/me", {"Cookie": cookie}).status == 200


def test_validade_rolante_7_dias_a_cada_uso(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock, FakeTransport(access_expires_in=30 * DAY))
    cookie, _csrf = login(app)
    issued = clock.now

    clock.advance(6 * DAY)
    me = app.handle("GET", "/api/me", {"Cookie": cookie})
    assert me.status == 200
    assert json.loads(me.body)["session"]["expires_at"] == issued + 13 * DAY
    cookie = renewed_cookie(me, cookie)
    assert me.set_cookies and f"Max-Age={TTL}" in me.set_cookies[-1]

    # Mais 6 dias (12 desde o login): continua logado porque rolou.
    clock.advance(6 * DAY)
    app2, _ = make_app(tmp_path, clock, FakeTransport(access_expires_in=30 * DAY))
    me2 = app2.handle("GET", "/api/me", {"Cookie": cookie})
    assert me2.status == 200
    assert json.loads(me2.body)["session"]["expires_at"] == issued + 19 * DAY


def test_refresh_automatico_quando_access_token_expira(tmp_path):
    clock = Clock()
    transport = FakeTransport(access_expires_in=3600)
    app, _ = make_app(tmp_path, clock, transport)
    cookie, _csrf = login(app)

    clock.advance(3601)  # access token venceu; sessão da Sophia não
    bootstrap = app.handle("GET", "/api/frontend/bootstrap", {"Cookie": cookie})
    assert bootstrap.status == 200
    assert transport.refresh_grants == ["refresh-token-1"]
    registry_text = (tmp_path / "registry.json").read_text(encoding="utf-8")
    assert "access-token-2" not in registry_text
    assert "refresh-token-2" not in registry_text

    # E após reiniciar, usa o refresh rotacionado guardado criptografado.
    clock.advance(3601)
    app2, _ = make_app(tmp_path, clock, transport)
    cookie = renewed_cookie(bootstrap, cookie)
    assert app2.handle(
        "GET", "/api/frontend/bootstrap", {"Cookie": cookie}
    ).status == 200
    assert transport.refresh_grants == ["refresh-token-1", "refresh-token-2"]


def test_refresh_revogado_encerra_sessao_sem_apagar_config_e_estado(tmp_path):
    clock = Clock()
    transport = FakeTransport(access_expires_in=3600)
    app, _ = make_app(tmp_path, clock, transport)
    cookie, csrf = login(app)
    headers = {"Cookie": cookie, "X-CSRF-Token": csrf}
    assert app.handle(
        "PUT", f"/api/guilds/{GUILD}/config", headers,
        json.dumps({"prefix": "?"}).encode(),
    ).status == 200
    assert app.handle(
        "PUT", "/api/frontend/state", headers,
        json.dumps({"selected_guild_id": str(GUILD),
                    "current_module_id": "comunidade",
                    "theme": "dark", "locale": "en-US"}).encode(),
    ).status == 200

    transport.refresh_fails = True
    clock.advance(3601)
    assert app.handle("GET", "/api/me", {"Cookie": cookie}).status == 401
    data = json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))
    assert data["panel_sessions"] == {}
    assert data["panel_states"][USER_ID]["theme"] == "dark"
    guilds = json.loads((tmp_path / "guild_configs.json").read_text(encoding="utf-8"))
    assert guilds[str(GUILD)]["prefix"] == "?"


def test_expiracao_por_inatividade_perde_acesso_mas_mantem_tudo(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock, FakeTransport(access_expires_in=30 * DAY))
    cookie, csrf = login(app)
    headers = {"Cookie": cookie, "X-CSRF-Token": csrf}
    app.handle("PUT", f"/api/guilds/{GUILD}/config", headers,
               json.dumps({"prefix": "s!"}).encode())
    app.handle("PUT", "/api/frontend/state", headers,
               json.dumps({"selected_guild_id": str(GUILD),
                           "current_module_id": "engajamento",
                           "theme": "light", "locale": "es-ES"}).encode())

    clock.advance(TTL + 1)  # 7 dias sem uso: token/sessão expirados
    assert app.handle("GET", "/api/me", {"Cookie": cookie}).status == 401
    assert app.handle("GET", "/auth/me", {"Cookie": cookie}).status == 401
    data = json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))
    assert data["panel_sessions"] == {}
    assert data["panel_states"][USER_ID]["selected_guild_id"] == str(GUILD)
    assert data["panel_states"][USER_ID]["locale"] == "es-ES"
    guilds = json.loads((tmp_path / "guild_configs.json").read_text(encoding="utf-8"))
    assert guilds[str(GUILD)]["prefix"] == "s!"

    # Novo login restaura servidor/módulo/breadcrumb/preferências.
    cookie2, _csrf2 = login(app)
    bootstrap = json.loads(app.handle(
        "GET", "/api/frontend/bootstrap", {"Cookie": cookie2}).body)
    assert bootstrap["state"]["selected_guild_id"] == str(GUILD)
    assert bootstrap["state"]["current_module_id"] == "engajamento"
    assert bootstrap["preferences"] == {"theme": "light", "locale": "es-ES"}
    assert [item["label"] for item in bootstrap["breadcrumb"]] == [
        "Início", "Painel de controle", "MAB GEEK", "Engajamento",
    ]


def test_breadcrumb_estado_e_preferencias_no_contrato(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock)
    cookie, csrf = login(app)

    bootstrap = json.loads(app.handle(
        "GET", "/api/frontend/bootstrap", {"Cookie": cookie}).body)
    assert [item["label"] for item in bootstrap["breadcrumb"]] == [
        "Início", "Painel de controle",
    ]
    assert bootstrap["breadcrumb"][-1]["current"] is True
    assert bootstrap["state"]["theme"] == "system"
    assert bootstrap["state"]["locale"] == "pt-BR"

    # PUT exige CSRF e valida servidor (RBAC), módulo, tema e idioma.
    payload = {"selected_guild_id": str(GUILD), "current_module_id": "comunidade",
               "theme": "dark", "locale": "en-US"}
    assert app.handle("PUT", "/api/frontend/state", {"Cookie": cookie},
                      json.dumps(payload).encode()).status == 403
    headers = {"Cookie": cookie, "X-CSRF-Token": csrf}
    for bad in (
        {"theme": "roxo"}, {"locale": "fr-FR"}, {"current_module_id": "nada"},
        {"breadcrumb": []},
    ):
        assert app.handle("PUT", "/api/frontend/state", headers,
                          json.dumps(bad).encode()).status == 400, bad
    assert app.handle(
        "PUT", "/api/frontend/state", headers,
        json.dumps({"selected_guild_id": str(GUILD_MEMBER)}).encode(),
    ).status == 403  # só membro: fora do RBAC por guild_id

    saved = app.handle("PUT", "/api/frontend/state", headers,
                       json.dumps(payload).encode())
    assert saved.status == 200
    state = json.loads(saved.body)["state"]
    assert state["selected_guild_id"] == str(GUILD)
    assert [item["label"] for item in state["breadcrumb"]] == [
        "Início", "Painel de controle", "MAB GEEK", "Comunidade",
    ]
    assert state["breadcrumb"][-1]["current"] is True
    assert state["breadcrumb"][-1]["path"] == f"/painel/servidores/{GUILD}/comunidade"

    # Navegar num módulo atualiza o estado e devolve breadcrumb + estado.
    module = json.loads(app.handle(
        "GET", f"/api/guilds/{GUILD}/modules/registros", {"Cookie": cookie}).body)
    assert [item["label"] for item in module["breadcrumb"]] == [
        "Início", "Painel de controle", "MAB GEEK", "Registros",
    ]
    assert module["state"]["current_module_id"] == "registros"
    assert module["state"]["theme"] == "dark"  # preferência preservada

    # Reinício + bootstrap restaura tudo.
    app2, _ = make_app(tmp_path, clock)
    restored = json.loads(app2.handle(
        "GET", "/api/frontend/bootstrap", {"Cookie": cookie}).body)
    assert restored["state"]["current_module_id"] == "registros"
    assert restored["preferences"] == {"theme": "dark", "locale": "en-US"}
    assert restored["breadcrumb"][-1]["label"] == "Registros"


def test_csrf_e_rbac_apos_reinicio_e_logout_revoga_sessao(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock)
    cookie, csrf = login(app)
    app2, _ = make_app(tmp_path, clock)

    payload = json.dumps({"prefix": "?"}).encode()
    assert app2.handle(
        "PUT", f"/api/guilds/{GUILD}/config", {"Cookie": cookie}, payload
    ).status == 403
    assert app2.handle(
        "PUT", f"/api/guilds/{GUILD}/config",
        {"Cookie": cookie, "X-CSRF-Token": csrf}, payload,
    ).status == 200
    assert app2.handle(
        "GET", f"/api/guilds/{GUILD_MEMBER}/modules/conta", {"Cookie": cookie}
    ).status == 403

    assert app2.handle(
        "POST", "/auth/logout", {"Cookie": cookie, "X-CSRF-Token": csrf}
    ).status == 200
    app3, _ = make_app(tmp_path, clock)
    assert app3.handle("GET", "/api/me", {"Cookie": cookie}).status == 401
    # Estado/preferências não são apagados no logout.
    data = json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))
    assert USER_ID in data["panel_states"]


def test_registro_adulterado_invalida_sessao():
    repository = InMemoryPanelSessionRepository()
    store = PanelSessionStore(repository, secret="segredo-de-teste", ttl_seconds=TTL)
    session = store.create(
        session_id="sid-de-teste", user_id=USER_ID, access_token="access",
        expires_at=1_900_000_000, issued_at=1_800_000_000,
        refresh_token="refresh",
    )
    assert store.get("sid-de-teste", now=1_800_000_100).csrf_token == session.csrf_token
    record = repository.list_all()[0]
    from dataclasses import replace

    repository.save(replace(record, access_token_ciphertext="v1.adulterado.x.y"))
    assert store.get("sid-de-teste", now=1_800_000_100) is None
    assert repository.list_all() == []


def test_estado_sem_servidor_nao_aceita_modulo(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock)
    cookie, csrf = login(app)
    response = app.handle(
        "PUT", "/api/frontend/state",
        {"Cookie": cookie, "X-CSRF-Token": csrf},
        json.dumps({"current_module_id": "conta"}).encode(),
    )
    assert response.status == 400
    with pytest.raises(ValueError):
        PanelSessionStore(InMemoryPanelSessionRepository(), secret="")


def test_dado_nao_salvo_e_perdido_ao_perder_sessao_sem_rascunho_local(tmp_path):
    """Regra do Dohko: só o salvo no servidor volta; o resto é perdido."""
    clock = Clock()
    app, _ = make_app(tmp_path, clock, FakeTransport(access_expires_in=30 * DAY))
    cookie, csrf = login(app)
    headers = {"Cookie": cookie, "X-CSRF-Token": csrf}
    # Salvo explicitamente no servidor: persiste e é restaurado.
    assert app.handle(
        "PUT", f"/api/guilds/{GUILD}/config", headers,
        json.dumps({"prefix": "s!"}).encode(),
    ).status == 200
    assert app.handle(
        "PUT", "/api/frontend/state", headers,
        json.dumps({"selected_guild_id": str(GUILD),
                    "current_module_id": "comunidade",
                    "theme": "dark", "locale": "pt-BR"}).encode(),
    ).status == 200
    bootstrap = json.loads(app.handle(
        "GET", "/api/frontend/bootstrap", {"Cookie": cookie}).body)
    assert bootstrap["persistence"] == {
        "source": "server",
        "saved_data_restored": True,
        "unsaved_changes_persisted": False,
        "local_draft_recovery": False,
    }

    # Alterações "na tela" nunca enviadas/salvas + tentativa após expirar:
    # nada disso pode reaparecer depois do novo login.
    clock.advance(TTL + 1)
    assert app.handle(
        "PUT", f"/api/guilds/{GUILD}/config", headers,
        json.dumps({"prefix": "r!"}).encode(),
    ).status == 401
    assert app.handle(
        "PUT", "/api/frontend/state", headers,
        json.dumps({"theme": "light", "locale": "en-US",
                    "current_module_id": "voz"}).encode(),
    ).status == 401

    cookie2, _csrf2 = login(app)
    restored = json.loads(app.handle(
        "GET", "/api/frontend/bootstrap", {"Cookie": cookie2}).body)
    assert restored["state"]["current_module_id"] == "comunidade"
    assert restored["preferences"] == {"theme": "dark", "locale": "pt-BR"}
    guild = json.loads(app.handle(
        "GET", f"/api/guilds/{GUILD}", {"Cookie": cookie2}).body)
    assert guild["config"]["prefix"] == "s!"
    registry_text = (tmp_path / "registry.json").read_text(encoding="utf-8")
    assert "rascunho" not in registry_text


def test_favorite_guild_ids_persistidos_no_servidor(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock, FakeTransport(access_expires_in=30 * DAY))
    cookie, csrf = login(app)
    headers = {"Cookie": cookie, "X-CSRF-Token": csrf}

    # Padrão vazio; PUT exige CSRF, valida formato e RBAC (só administra).
    state = json.loads(app.handle(
        "GET", "/api/frontend/state", {"Cookie": cookie}).body)["state"]
    assert state["favorite_guild_ids"] == []
    assert app.handle("PUT", "/api/frontend/state", {"Cookie": cookie},
                      json.dumps({"favorite_guild_ids": [str(GUILD)]}).encode()
                      ).status == 403
    for bad in ({"favorite_guild_ids": "111"}, {"favorite_guild_ids": [True]},
                {"favorite_guild_ids": ["abc"]},
                {"favorite_guild_ids": [str(GUILD)] * 101}):
        assert app.handle("PUT", "/api/frontend/state", headers,
                          json.dumps(bad).encode()).status == 400, bad
    assert app.handle(
        "PUT", "/api/frontend/state", headers,
        json.dumps({"favorite_guild_ids": [str(GUILD_MEMBER)]}).encode(),
    ).status == 403  # só membro: fora do RBAC

    # Salva (deduplicando), lê de volta e sobrevive a reinício + expiração.
    saved = app.handle(
        "PUT", "/api/frontend/state", headers,
        json.dumps({"favorite_guild_ids": [str(GUILD), GUILD]}).encode())
    assert saved.status == 200
    assert json.loads(saved.body)["state"]["favorite_guild_ids"] == [str(GUILD)]
    data = json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))
    assert data["panel_states"][USER_ID]["favorite_guild_ids"] == [str(GUILD)]

    clock.advance(TTL + 1)  # sessão expira; favorito salvo permanece
    app2, _ = make_app(tmp_path, clock, FakeTransport(access_expires_in=30 * DAY))
    cookie2, csrf2 = login(app2)
    restored = json.loads(app2.handle(
        "GET", "/api/frontend/state", {"Cookie": cookie2}).body)["state"]
    assert restored["favorite_guild_ids"] == [str(GUILD)]

    # Limpar favoritos é explícito (lista vazia), sem persistência local.
    cleared = app2.handle(
        "PUT", "/api/frontend/state",
        {"Cookie": cookie2, "X-CSRF-Token": csrf2},
        json.dumps({"favorite_guild_ids": []}).encode())
    assert json.loads(cleared.body)["state"]["favorite_guild_ids"] == []
