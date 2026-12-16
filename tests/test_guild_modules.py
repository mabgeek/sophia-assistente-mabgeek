"""Módulos por servidor: moderação, suporte, conteúdo e voz (back-end real)."""

import copy
import json

import pytest
from test_panel import CONFIG, GUILD_ABSENT, GUILD_OWNER, FakeTransport, login

from mabgeek_discord.bot.domain import IncomingMessage
from mabgeek_discord.bot.guild_modules import (
    GuildModuleConfig,
    InMemoryGuildModuleConfigRepository,
    InMemoryModerationCaseRepository,
    ModuleValidationError,
    evaluate_automod,
    validate_settings,
)
from mabgeek_discord.bot.guilds import (
    GuildConfigService,
    InMemoryGuildConfigRepository,
)
from mabgeek_discord.bot.registry import (
    JsonDiscordUserRepository,
    JsonPanelSessionRepository,
    JsonPanelStateRepository,
)
from mabgeek_discord.bot.service import SophiaBotService
from mabgeek_discord.bot.storage import StorageConfig, create_repositories
from mabgeek_discord.client import DiscordClient
from mabgeek_discord.panel import PanelApp, PanelService, PanelSessionStore
from mabgeek_discord.sso import SsoService

CHANNEL = "555555555555555555"
TARGET = "666666666666666666"


class ModuleTransport(FakeTransport):
    """Acrescenta publicação de mensagem e ações de moderação ao fake."""

    def __call__(self, request):
        if "/channels/" in request.url and request.url.endswith("/messages") \
                and request.method == "POST":
            self.requests.append(request)
            return json.dumps({
                "id": "777777777777777777",
                "channel_id": CHANNEL,
                "author": {"username": "Sophia"},
                "content": "",
                "timestamp": "2026-12-16T10:00:00Z",
            }).encode()
        if "/members/" in request.url or "/bans/" in request.url:
            self.requests.append(request)
            return b""  # 204
        return super().__call__(request)


def make_module_app(tmp_path):
    transport = ModuleTransport()
    registry = tmp_path / "registry.json"
    sso = SsoService(CONFIG.sso, transport=transport)
    repositories = create_repositories(StorageConfig(
        backend="json", registry_file=str(registry),
        guild_configs_file=str(tmp_path / "guild_configs.json"),
        reaction_roles_file=str(tmp_path / "reaction_roles.json"),
        button_roles_file=str(tmp_path / "button_roles.json"),
        audit_events_file=str(tmp_path / "audit_events.json"),
        admin_users_file=str(tmp_path / "admin_users.json"),
    ))
    service = PanelService(
        CONFIG,
        oauth_client=sso.oauth,
        bot_client=DiscordClient(CONFIG.bot_token, transport=transport),
        guild_service=GuildConfigService(repositories.guild_configs),
        role_repository=repositories.button_roles,
        reaction_repository=repositories.reaction_roles,
        audit_repository=repositories.audit_events,
        state_repository=JsonPanelStateRepository(registry),
        module_config_repository=repositories.module_configs,
        support_ticket_repository=repositories.support_tickets,
        announcement_repository=repositories.announcements,
        moderation_case_repository=repositories.moderation_cases,
    )
    app = PanelApp(
        sso_service=sso, panel_service=service,
        session_store=PanelSessionStore(
            JsonPanelSessionRepository(registry),
            secret=CONFIG.sso.session_secret,
            ttl_seconds=CONFIG.sso.session_ttl_seconds,
            user_repository=JsonDiscordUserRepository(registry),
        ),
    )
    return app, transport, repositories


def call(app, method, path, cookie, csrf=None, payload=None):
    headers = {"Cookie": cookie}
    if csrf:
        headers["X-CSRF-Token"] = csrf
    body = json.dumps(payload).encode() if payload is not None else b""
    response = app.handle(method, path, headers, body)
    return response.status, json.loads(response.body) if response.body else {}


def module_path(module, suffix=""):
    return f"/api/guilds/{GUILD_OWNER}/modules/{module}{suffix}"


def test_modulos_trazem_padrao_real_e_vazio_honesto(tmp_path):
    app, *_ = make_module_app(tmp_path)
    cookie, _csrf = login(app)
    for module in ("moderacao", "suporte", "conteudo", "voz"):
        status, body = call(app, "GET", module_path(module), cookie)
        assert status == 200
        assert body["demo"] is False
        assert body["module"]["status"] == "implemented"
        assert body["data"]["config"]["enabled"] is False
    _s, body = call(app, "GET", module_path("suporte"), cookie)
    assert body["data"]["tickets"] == []
    assert body["data"]["totals"]["open"] == 0
    _s, body = call(app, "GET", module_path("moderacao"), cookie)
    assert body["data"]["cases"] == []


def test_config_exige_csrf_rbac_e_valida_campos(tmp_path):
    app, *_ = make_module_app(tmp_path)
    cookie, csrf = login(app)
    payload = {"enabled": True, "settings": {"automod_enabled": True}}
    status, _ = call(app, "PUT", module_path("moderacao", "/config"),
                     cookie, payload=payload)
    assert status == 403  # sem CSRF
    status, _ = call(
        app, "PUT",
        f"/api/guilds/{GUILD_ABSENT}/modules/moderacao/config",
        cookie, csrf, payload)
    assert status == 403  # Sophia ausente / fora do RBAC
    status, body = call(app, "PUT", module_path("moderacao", "/config"),
                        cookie, csrf,
                        {"settings": {"campo_inventado": True}})
    assert status == 400
    assert "campo_inventado" in body["error"]
    status, _ = call(app, "PUT", module_path("voz", "/config"), cookie, csrf,
                     {"settings": {"default_bitrate_kbps": 9999}})
    assert status == 400
    status, _ = call(app, "PUT", module_path("voz", "/config"), cookie, csrf,
                     {"settings": {"naming_template": "Sala fixa"}})
    assert status == 400  # sem {user}
    status, body = call(app, "PUT", module_path("moderacao", "/config"),
                        cookie, csrf, payload)
    assert status == 200
    assert body["data"]["config"]["enabled"] is True
    assert body["data"]["config"]["settings"]["automod_enabled"] is True
    # Persistiu: nova leitura (e novo repository no mesmo arquivo) enxerga.
    _s, body = call(app, "GET", module_path("moderacao"), cookie)
    assert body["data"]["config"]["enabled"] is True


def test_config_persiste_entre_instancias_json(tmp_path):
    registry = tmp_path / "registry.json"
    config = StorageConfig(backend="json", registry_file=str(registry))
    first = create_repositories(config)
    first.module_configs.save(GuildModuleConfig(
        guild_id=str(GUILD_OWNER), module_id="voz", enabled=True,
        settings={"lobby_channel_id": CHANNEL},
    ))
    second = create_repositories(config)
    saved = second.module_configs.get(f"{GUILD_OWNER}:voz")
    assert saved.enabled is True
    assert saved.settings["lobby_channel_id"] == CHANNEL
    assert saved.settings["naming_template"] == "Sala de {user}"


def test_ticket_ciclo_de_vida(tmp_path):
    app, *_ = make_module_app(tmp_path)
    cookie, csrf = login(app)
    call(app, "PUT", module_path("suporte", "/config"), cookie, csrf,
         {"enabled": True, "settings": {"categories": ["geral", "pagamento"]}})
    status, body = call(app, "POST", module_path("suporte", "/tickets"),
                        cookie, csrf,
                        {"subject": "Não consigo entrar", "category": "geral",
                         "priority": "high"})
    assert status == 201
    ticket = body["ticket"]
    assert ticket["status"] == "open"
    assert ticket["requester_name"] == "Dohko"
    status, _ = call(app, "POST", module_path("suporte", "/tickets"),
                     cookie, csrf,
                     {"subject": "X", "category": "inexistente"})
    assert status == 400
    status, body = call(
        app, "PUT", module_path("suporte", f"/tickets/{ticket['id']}"),
        cookie, csrf, {"status": "in_progress",
                       "assigned_to_user_id": TARGET})
    assert status == 200
    assert body["ticket"]["status"] == "in_progress"
    assert body["ticket"]["assigned_to_user_id"] == TARGET
    _s, body = call(app, "GET", module_path("suporte"), cookie)
    assert body["data"]["totals"]["in_progress"] == 1
    status, _ = call(
        app, "PUT", module_path("suporte", "/tickets/ticket-nada"),
        cookie, csrf, {"status": "closed"})
    assert status == 404


def test_anuncio_rascunho_agendado_aprovacao_e_publicacao(tmp_path):
    app, transport, _repos = make_module_app(tmp_path)
    cookie, csrf = login(app)
    call(app, "PUT", module_path("conteudo", "/config"), cookie, csrf,
         {"enabled": True,
          "settings": {"default_channel_id": CHANNEL,
                       "require_approval": True}})
    status, body = call(
        app, "POST", module_path("conteudo", "/announcements"), cookie, csrf,
        {"title": "Evento de sábado", "body": "Começa às 15h.",
         "scheduled_for": "2027-01-10T15:00:00Z"})
    assert status == 201
    announcement = body["announcement"]
    assert announcement["status"] == "scheduled"
    assert announcement["channel_id"] == CHANNEL
    # Exige aprovação: publicar direto é recusado.
    status, _ = call(
        app, "POST",
        module_path("conteudo", f"/announcements/{announcement['id']}/publish"),
        cookie, csrf, {})
    assert status == 400
    status, body = call(
        app, "POST",
        module_path("conteudo", f"/announcements/{announcement['id']}/approve"),
        cookie, csrf, {})
    assert status == 200 and body["announcement"]["status"] == "approved"
    status, body = call(
        app, "POST",
        module_path("conteudo", f"/announcements/{announcement['id']}/publish"),
        cookie, csrf, {})
    assert status == 200
    assert body["announcement"]["status"] == "published"
    assert body["announcement"]["message_id"] == "777777777777777777"
    posted = [r for r in transport.requests
              if r.method == "POST" and "/messages" in r.url]
    assert posted and b"Evento de" in posted[-1].body
    # Publicado não edita nem exclui; agendamento no passado é recusado.
    status, _ = call(
        app, "PUT",
        module_path("conteudo", f"/announcements/{announcement['id']}"),
        cookie, csrf, {"title": "Outro"})
    assert status == 400
    status, _ = call(
        app, "POST", module_path("conteudo", "/announcements"), cookie, csrf,
        {"title": "Passado", "scheduled_for": "2020-01-01T00:00:00Z"})
    assert status == 400


def test_moderacao_manual_registra_e_executa_timeout(tmp_path):
    app, transport, _repos = make_module_app(tmp_path)
    cookie, csrf = login(app)
    status, body = call(
        app, "POST", module_path("moderacao", "/cases"), cookie, csrf,
        {"action": "warn", "target_user_id": TARGET, "reason": "Spam"})
    assert status == 201
    assert body["case"]["action"] == "warn"
    status, body = call(
        app, "POST", module_path("moderacao", "/cases"), cookie, csrf,
        {"action": "timeout", "target_user_id": TARGET, "reason": "Flood",
         "duration_minutes": 60})
    assert status == 201
    assert body["case"]["duration_minutes"] == 60
    patches = [r for r in transport.requests if r.method == "PATCH"]
    assert patches and f"/members/{TARGET}" in patches[-1].url
    assert b"communication_disabled_until" in patches[-1].body
    status, _ = call(
        app, "POST", module_path("moderacao", "/cases"), cookie, csrf,
        {"action": "timeout", "target_user_id": TARGET})
    assert status == 400  # sem duração
    status, _ = call(
        app, "POST", module_path("moderacao", "/cases"), cookie, csrf,
        {"action": "automod_block", "target_user_id": TARGET})
    assert status == 400  # automod não é ação manual
    _s, body = call(app, "GET", module_path("moderacao"), cookie)
    assert body["data"]["totals"]["cases"] == 2


def test_automod_regras_e_registro_do_bot():
    config = GuildModuleConfig(
        guild_id=str(GUILD_OWNER), module_id="moderacao", enabled=True,
        settings={
            "automod_enabled": True, "blocked_words": ["spam"],
            "block_invite_links": True, "max_mentions": 2,
        },
    )
    assert evaluate_automod(config, "isso é spam!").rule == "blocked_word"
    assert evaluate_automod(config, "spammer não casa") is None
    assert evaluate_automod(
        config, "entra discord.gg/abc").rule == "invite_link"
    assert evaluate_automod(
        config, "<@1> <@2> <@3>").rule == "mention_spam"
    desligado = GuildModuleConfig(
        guild_id=str(GUILD_OWNER), module_id="moderacao", enabled=False,
        settings={"automod_enabled": True, "blocked_words": ["spam"]},
    )
    assert evaluate_automod(desligado, "spam") is None

    configs = InMemoryGuildModuleConfigRepository([config])
    cases = InMemoryModerationCaseRepository()
    bot = SophiaBotService(
        guild_service=GuildConfigService(InMemoryGuildConfigRepository()),
        role_service=None,
        module_config_repository=configs,
        moderation_case_repository=cases,
    )
    decision = bot.check_automod(
        IncomingMessage(content="spam aqui", author_is_bot=False,
                        mentions_bot=False, guild_id=GUILD_OWNER),
        author_id=int(TARGET), author_name="alguem",
    )
    assert decision is not None and decision.action == "delete"
    recorded = cases.list_all()
    assert len(recorded) == 1
    assert recorded[0].action == "automod_block"
    # Bot/DM nunca são barrados.
    assert bot.check_automod(IncomingMessage(
        content="spam", author_is_bot=True, mentions_bot=False,
        guild_id=GUILD_OWNER)) is None


def test_validate_settings_estrito():
    with pytest.raises(ModuleValidationError):
        validate_settings("suporte", {"categories": []})
    with pytest.raises(ModuleValidationError):
        validate_settings("moderacao", {"blocked_words": ["x"] * 51})
    merged = validate_settings(
        "moderacao", {"blocked_words": ["SPAM", "spam"]})
    assert merged["blocked_words"] == ["spam"]  # minúsculas, sem duplicar


class _FakeCollection:
    def __init__(self):
        self.docs = {}

    def find_one(self, query):
        doc = self.docs.get(query["_id"])
        return copy.deepcopy(doc) if doc else None

    def find(self, _query):
        return [copy.deepcopy(doc) for doc in self.docs.values()]

    def replace_one(self, query, doc, upsert=False):
        self.docs[query["_id"]] = copy.deepcopy(doc)

    def delete_one(self, query):
        removed = self.docs.pop(query["_id"], None)

        class Result:
            deleted_count = 1 if removed else 0

        return Result()


class _FakeMongo:
    def __init__(self):
        self.collections = {}

    def __getitem__(self, name):
        return self.collections.setdefault(name, _FakeCollection())


def test_modulos_nos_tres_backends(tmp_path):
    backends = [
        create_repositories(StorageConfig(
            backend="json", registry_file=str(tmp_path / "registry.json"))),
        create_repositories(StorageConfig(
            backend="sql",
            database_url=f"sqlite:///{tmp_path}/sophia.db")),
        create_repositories(
            StorageConfig(backend="mongodb", mongodb_uri="mongodb://fake"),
            mongo_database=_FakeMongo()),
    ]
    for repositories in backends:
        repositories.module_configs.save(GuildModuleConfig(
            guild_id=str(GUILD_OWNER), module_id="suporte", enabled=True))
        saved = repositories.module_configs.get(f"{GUILD_OWNER}:suporte")
        assert saved.enabled is True
        assert repositories.support_tickets.list_all() == []
        assert repositories.announcements.list_all() == []
        assert repositories.moderation_cases.list_all() == []
