"""Testes de cargos por reação: modos, repositório, painel e Gateway (fakes)."""

import asyncio
import json
import urllib.parse
from types import SimpleNamespace

import pytest

from mabgeek_discord.bot.reaction_roles import (
    EmojiRef,
    InMemoryReactionRoleRepository,
    JsonFileReactionRoleRepository,
    ReactionRoleMode,
    ReactionRolePair,
    ReactionRolePanel,
    ReactionRoleService,
    parse_emoji,
    reaction_path,
)
from mabgeek_discord.bot.service import SophiaBotService
from mabgeek_discord.client import DiscordClient, HttpRequest
from mabgeek_discord.panel import PanelApp, PanelConfig, PanelService, PanelSessionStore
from mabgeek_discord.sso import SsoConfig, SsoService

GUILD = 111111111111111111
CHANNEL = 222222222222222222
MESSAGE = 333333333333333333
ROLE_A = 444444444444444444
ROLE_B = 555555555555555555


def make_panel(mode=ReactionRoleMode.NORMAL, message_id=MESSAGE):
    return ReactionRolePanel(
        id="painel1",
        guild_id=GUILD,
        channel_id=CHANNEL,
        message_id=message_id,
        title="Escolha sua cor",
        mode=mode,
        pairs=(
            ReactionRolePair(emoji=parse_emoji("🔴"), role_id=ROLE_A, label="Vermelho"),
            ReactionRolePair(
                emoji=parse_emoji("<:azul:123456789012345678>"),
                role_id=ROLE_B,
                label="Azul",
            ),
        ),
    )


def react(service, emoji="🔴", added=True, roles=(), bot=False, message=MESSAGE):
    return service.handle_reaction(
        guild_id=GUILD,
        channel_id=CHANNEL,
        message_id=message,
        emoji=parse_emoji(emoji),
        added=added,
        author_is_bot=bot,
        current_role_ids=roles,
    )


# --- emoji -------------------------------------------------------------------

def test_parse_emoji_unicode_custom_and_invalid():
    assert parse_emoji("🎮").key == "🎮"
    custom = parse_emoji("<a:party:123456789012345678>")
    assert custom.key == "party:123456789012345678"
    assert custom.display == "<a:party:123456789012345678>"
    assert parse_emoji("party:123456789012345678").key == custom.key
    for invalid in ("", "gamer", "dois emojis 🎮🎮", "<:x:1>"):
        with pytest.raises(ValueError):
            parse_emoji(invalid)
    path = reaction_path(CHANNEL, MESSAGE, parse_emoji("🎮"))
    assert path.endswith("/reactions/%F0%9F%8E%AE/@me")


def test_panel_validation_limits_and_duplicates():
    with pytest.raises(ValueError):
        ReactionRolePanel(id="x", guild_id=GUILD, channel_id=CHANNEL, pairs=())
    dup = (
        ReactionRolePair(emoji=parse_emoji("🔴"), role_id=ROLE_A),
        ReactionRolePair(emoji=parse_emoji("🔴"), role_id=ROLE_B),
    )
    with pytest.raises(ValueError):
        ReactionRolePanel(id="x", guild_id=GUILD, channel_id=CHANNEL, pairs=dup)
    panel = make_panel()
    assert ReactionRolePanel.from_dict(panel.to_dict()) == panel
    embed = panel.embed_dict()
    assert "🔴" in embed["description"] and f"<@&{ROLE_A}>" in embed["description"]


# --- modos -------------------------------------------------------------------

@pytest.mark.parametrize(
    "mode,added,roles,add,remove,remove_reaction",
    [
        (ReactionRoleMode.NORMAL, True, (), (ROLE_A,), (), False),
        (ReactionRoleMode.NORMAL, False, (ROLE_A,), (), (ROLE_A,), False),
        (ReactionRoleMode.UNIQUE, True, (ROLE_B,), (ROLE_A,), (ROLE_B,), False),
        (ReactionRoleMode.UNIQUE, False, (ROLE_A,), (), (ROLE_A,), False),
        (ReactionRoleMode.BINDING, True, (), (ROLE_A,), (), False),
        (ReactionRoleMode.BINDING, True, (ROLE_B,), (), (), True),
        (ReactionRoleMode.BINDING, False, (ROLE_A,), (), (), False),
        (ReactionRoleMode.VERIFY, True, (), (ROLE_A,), (), True),
        (ReactionRoleMode.VERIFY, False, (ROLE_A,), (), (), False),
        (ReactionRoleMode.DROP, True, (ROLE_A,), (), (ROLE_A,), True),
        (ReactionRoleMode.DROP, False, (), (), (), False),
        (ReactionRoleMode.REVERSED, True, (ROLE_A,), (), (ROLE_A,), False),
        (ReactionRoleMode.REVERSED, False, (), (ROLE_A,), (), False),
    ],
)
def test_modes(mode, added, roles, add, remove, remove_reaction):
    service = ReactionRoleService(
        InMemoryReactionRoleRepository([make_panel(mode)])
    )
    result = react(service, added=added, roles=roles)
    assert result is not None
    assert result.add_role_ids == add
    assert result.remove_role_ids == remove
    assert result.remove_user_reaction is remove_reaction


def test_custom_emoji_and_ignores_bots_and_unknown():
    service = ReactionRoleService(
        InMemoryReactionRoleRepository([make_panel()])
    )
    result = react(service, emoji="<:azul:123456789012345678>")
    assert result.add_role_ids == (ROLE_B,)
    assert react(service, bot=True) is None
    assert react(service, emoji="🟢") is None
    assert react(service, message=999) is None
    # Já tem o cargo: nada a fazer (sem chamada à toa no adaptador).
    assert react(service, roles=(ROLE_A,)).add_role_ids == ()


def test_json_repository_shared_and_reloads(tmp_path):
    path = tmp_path / "reaction_roles.json"
    repo_a = JsonFileReactionRoleRepository(path)
    repo_a.save(make_panel())
    repo_b = JsonFileReactionRoleRepository(path)  # outro processo (bot)
    assert repo_b.find_by_message(GUILD, CHANNEL, MESSAGE).id == "painel1"
    assert repo_b.list_for_guild(GUILD)[0].pairs[1].emoji.id == 123456789012345678
    assert repo_b.delete("painel1") is True
    assert repo_a.list_all() == []


def test_bot_service_respects_guild_toggle():
    from mabgeek_discord.bot.guilds import (
        GuildConfigService,
        InMemoryGuildConfigRepository,
    )

    guilds = GuildConfigService(InMemoryGuildConfigRepository())
    guilds.update(GUILD, "MAB GEEK", reaction_roles_enabled=False)
    service = SophiaBotService(
        guild_service=guilds,
        reaction_service=ReactionRoleService(
            InMemoryReactionRoleRepository([make_panel()])
        ),
    )
    assert service.handle_reaction(
        guild_id=GUILD, channel_id=CHANNEL, message_id=MESSAGE,
        emoji=EmojiRef(name="🔴"), added=True, author_is_bot=False,
        current_role_ids=[],
    ) is None


# --- cliente REST --------------------------------------------------------------

def test_client_create_message_reaction_and_roles():
    requests: list[HttpRequest] = []

    def transport(request: HttpRequest) -> bytes:
        requests.append(request)
        if request.method == "POST" and request.url.endswith("/messages"):
            return json.dumps({
                "id": str(MESSAGE), "channel_id": str(CHANNEL),
                "author": {"username": "sophia"}, "content": "",
                "timestamp": "2026-12-14T00:00:00Z", "attachments": [],
            }).encode()
        if request.method == "PUT" and "/reactions/" in request.url:
            return b""  # 204
        if request.url.endswith("/roles"):
            return json.dumps([
                {"id": str(ROLE_A), "name": "Vermelho", "position": 3},
                {"id": str(GUILD), "name": "@everyone", "position": 0},
            ]).encode()
        raise AssertionError(request.url)

    client = DiscordClient("token-de-teste", transport=transport)
    message = client.create_message(str(CHANNEL), embeds=[{"title": "Oi"}])
    assert message.id == str(MESSAGE)
    body = json.loads(requests[0].body)
    assert body == {"embeds": [{"title": "Oi"}]}
    client.add_reaction(str(CHANNEL), str(MESSAGE), "azul:123456789012345678")
    assert "azul%3A123456789012345678" in requests[1].url
    assert [r.name for r in client.list_roles(str(GUILD))] == ["Vermelho", "@everyone"]


# --- painel (rotas com fake) ---------------------------------------------------

CLIENT_ID = "123456789012345678"
PANEL_CONFIG = PanelConfig(
    sso=SsoConfig(
        client_id=CLIENT_ID,
        client_secret="segredo-de-teste",
        redirect_uri="http://localhost:8000/auth/discord/callback",
        session_secret="sessao-de-teste",
        cookie_secure=False,
    ),
    bot_token="token-do-bot-de-teste",
)


class FakeTransport:
    """Discord falso: OAuth2 + bot (canais/cargos/mensagem/reação)."""

    def __init__(self):
        self.requests: list[HttpRequest] = []

    def __call__(self, request: HttpRequest) -> bytes:
        self.requests.append(request)
        auth = request.headers.get("Authorization", "")
        url = request.url
        if url.endswith("/oauth2/token"):
            return json.dumps({
                "access_token": "access-token-de-teste", "token_type": "Bearer",
                "expires_in": 604800, "scope": "identify guilds",
            }).encode()
        if url.endswith("/users/@me/guilds") and auth.startswith("Bearer "):
            return json.dumps([{
                "id": str(GUILD), "name": "MAB GEEK", "icon": None,
                "owner": True, "permissions": "0",
            }]).encode()
        if url.endswith("/users/@me/guilds") and auth.startswith("Bot "):
            return json.dumps([{"id": str(GUILD), "name": "MAB GEEK"}]).encode()
        if url.endswith("/users/@me"):
            return json.dumps({
                "id": "123456789012345678", "username": "dohko", "global_name": "Dohko",
                "avatar": None,
            }).encode()
        if url.endswith(f"/guilds/{GUILD}/channels"):
            return json.dumps([
                {"id": str(CHANNEL), "name": "cargos", "type": 0},
                {"id": "999", "name": "voz", "type": 2},
            ]).encode()
        if url.endswith(f"/guilds/{GUILD}/roles"):
            return json.dumps([
                {"id": str(ROLE_A), "name": "Vermelho", "position": 3},
                {"id": str(ROLE_B), "name": "Azul", "position": 2},
                {"id": str(GUILD), "name": "@everyone", "position": 0},
            ]).encode()
        if request.method == "POST" and url.endswith(f"/channels/{CHANNEL}/messages"):
            return json.dumps({
                "id": str(MESSAGE), "channel_id": str(CHANNEL),
                "author": {"username": "sophia"}, "content": "",
                "timestamp": "2026-12-14T00:00:00Z", "attachments": [],
            }).encode()
        if request.method == "GET" and url.endswith(
            f"/channels/{CHANNEL}/messages/{MESSAGE}"
        ):
            return json.dumps({
                "id": str(MESSAGE), "channel_id": str(CHANNEL),
                "author": {"username": "alguem"}, "content": "escolha",
                "timestamp": "2026-12-14T00:00:00Z", "attachments": [],
            }).encode()
        if request.method == "PUT" and "/reactions/" in url:
            return b""
        raise AssertionError(f"URL inesperada: {request.method} {url}")


def make_panel_app(tmp_path):
    from mabgeek_discord.bot.guilds import (
        GuildConfigService,
        JsonFileGuildConfigRepository,
    )
    from mabgeek_discord.bot.roles import JsonFileRoleBindingRepository

    transport = FakeTransport()
    sso = SsoService(PANEL_CONFIG.sso, transport=transport)
    service = PanelService(
        PANEL_CONFIG,
        oauth_client=sso.oauth,
        bot_client=DiscordClient(PANEL_CONFIG.bot_token, transport=transport),
        guild_service=GuildConfigService(
            JsonFileGuildConfigRepository(tmp_path / "guild_configs.json")
        ),
        role_repository=JsonFileRoleBindingRepository(tmp_path / "button_roles.json"),
        reaction_repository=JsonFileReactionRoleRepository(
            tmp_path / "reaction_roles.json"
        ),
    )
    app = PanelApp(
        sso_service=sso, panel_service=service, session_store=PanelSessionStore()
    )
    return app, transport


def login(app):
    start = app.handle("GET", "/auth/discord/login")
    state = start.set_cookies[0].split("=", 1)[1].split(";")[0]
    callback = app.handle(
        "GET",
        f"/auth/discord/callback?code=code-1&state={urllib.parse.quote(state)}",
        {"Cookie": f"sophia_oauth_state={state}"},
    )
    session = callback.set_cookies[0].split(";", 1)[0]
    me = json.loads(app.handle("GET", "/api/me", {"Cookie": session}).body)
    return session, me["csrf_token"]


PANEL_PAYLOAD = {
    "channel_id": str(CHANNEL),
    "title": "Escolha sua cor",
    "description": "Reaja abaixo",
    "mode": "unique",
    "pairs": [
        {"emoji": "🔴", "role_id": str(ROLE_A), "label": "Vermelho"},
        {"emoji": "<:azul:123456789012345678>", "role_id": str(ROLE_B), "label": "Azul"},
    ],
}


def test_panel_reaction_roles_crud_publish_and_auth(tmp_path):
    app, transport = make_panel_app(tmp_path)
    base = f"/api/guilds/{GUILD}/reaction-roles"
    assert app.handle("GET", base).status == 401  # sem sessão

    cookie, csrf = login(app)
    headers = {"Cookie": cookie}
    csrf_headers = {"Cookie": cookie, "X-CSRF-Token": csrf}

    channels = json.loads(
        app.handle("GET", f"/api/guilds/{GUILD}/channels", headers).body
    )["channels"]
    assert [c["name"] for c in channels] == ["cargos"]  # voz fora
    roles = json.loads(
        app.handle("GET", f"/api/guilds/{GUILD}/roles", headers).body
    )["roles"]
    assert [r["name"] for r in roles] == ["Vermelho", "Azul"]  # @everyone fora

    # Sem CSRF não cria; com CSRF cria (201) e lista.
    body = json.dumps(PANEL_PAYLOAD).encode()
    assert app.handle("POST", base, headers, body).status == 403
    created = app.handle("POST", base, csrf_headers, body)
    assert created.status == 201
    panel = json.loads(created.body)["reaction_role_panel"]
    assert panel["mode"] == "unique" and panel["message_id"] is None
    assert panel["pairs"][1]["emoji_key"] == "azul:123456789012345678"
    listed = json.loads(app.handle("GET", base, headers).body)
    assert len(listed["reaction_role_panels"]) == 1

    # Publicar: posta embed novo + adiciona as duas reações, guarda message_id.
    published = app.handle(
        "POST", f"{base}/{panel['id']}/publish", csrf_headers, b"{}"
    )
    assert published.status == 200
    saved = json.loads(published.body)["reaction_role_panel"]
    assert saved["message_id"] == str(MESSAGE)
    posts = [r for r in transport.requests if r.method == "POST"]
    assert json.loads(posts[-1].body)["embeds"][0]["title"] == "Escolha sua cor"
    reactions = [r for r in transport.requests if "/reactions/" in r.url]
    assert len(reactions) == 2
    assert "token-do-bot" not in published.body

    # Editar para mensagem existente e republicar: não posta de novo.
    edited = {**PANEL_PAYLOAD, "message_id": str(MESSAGE), "mode": "normal"}
    updated = app.handle(
        "PUT", f"{base}/{panel['id']}", csrf_headers, json.dumps(edited).encode()
    )
    assert updated.status == 200
    posts_before = len([r for r in transport.requests if r.method == "POST"])
    assert app.handle(
        "POST", f"{base}/{panel['id']}/publish", csrf_headers, b"{}"
    ).status == 200
    assert len([r for r in transport.requests if r.method == "POST"]) == posts_before

    # Validação e 404.
    bad = {**PANEL_PAYLOAD, "mode": "turbo"}
    assert app.handle(
        "POST", base, csrf_headers, json.dumps(bad).encode()
    ).status == 400
    assert app.handle(
        "DELETE", f"{base}/nao-existe", csrf_headers
    ).status == 404

    # Excluir.
    assert app.handle(
        "DELETE", f"{base}/{panel['id']}", csrf_headers
    ).status == 200
    assert json.loads(app.handle("GET", base, headers).body)[
        "reaction_role_panels"
    ] == []


# --- adaptador Gateway (handler raw com fakes, sem discord.py real) -----------

def test_adapter_raw_reaction_applies_roles_and_hierarchy():
    discord = pytest.importorskip("discord")
    from mabgeek_discord.bot.adapter import build_client, intents_for
    from mabgeek_discord.bot.config import BotConfig

    config = BotConfig(token="token-de-teste")
    assert intents_for(config).guild_reactions is True

    service = SophiaBotService(
        reaction_service=ReactionRoleService(
            InMemoryReactionRoleRepository([make_panel(ReactionRoleMode.VERIFY)])
        )
    )
    client = build_client(config, service)

    added, removed_reactions = [], []

    class FakeRole:
        def __init__(self, role_id, position):
            self.id, self.position = role_id, position

    role_a = FakeRole(ROLE_A, 3)
    member = SimpleNamespace(
        id=777, bot=False, roles=[],
        add_roles=lambda role, reason=None: _record(added, role.id),
        remove_roles=lambda role, reason=None: _record(added, -role.id),
    )

    async def _record(bucket, value):
        bucket.append(value)

    message = SimpleNamespace(
        remove_reaction=lambda emoji, user: _record(removed_reactions, user.id)
    )
    channel = SimpleNamespace(
        fetch_message=lambda message_id: _coro(message)
    )

    async def _coro(value):
        return value

    guild = SimpleNamespace(
        id=GUILD,
        me=SimpleNamespace(
            guild_permissions=SimpleNamespace(manage_roles=True),
            top_role=FakeRole(999, 10),
        ),
        get_role=lambda role_id: role_a if role_id == ROLE_A else None,
        get_member=lambda user_id: member,
        get_channel=lambda channel_id: channel,
    )
    client._connection = SimpleNamespace()  # não usado pelo handler
    client.get_guild = lambda guild_id: guild
    type(client).user = property(lambda self: SimpleNamespace(id=12345))

    payload = SimpleNamespace(
        guild_id=GUILD, channel_id=CHANNEL, message_id=MESSAGE,
        user_id=777, member=member,
        emoji=SimpleNamespace(name="🔴", id=None, animated=False),
    )
    asyncio.run(client.on_raw_reaction_add(payload))
    assert added == [ROLE_A]  # verify: deu o cargo
    assert removed_reactions == [777]  # verify: removeu a reação do membro

    # Reação da própria Sophia: ignorada.
    payload.user_id = 12345
    asyncio.run(client.on_raw_reaction_add(payload))
    assert added == [ROLE_A]
    assert discord is not None
