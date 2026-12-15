"""Testes de entrada/saída de membros: serviço puro + rota do painel, sem rede."""

import json

import pytest

from mabgeek_discord.bot.config import BotConfig
from mabgeek_discord.bot.guilds import (
    GuildConfig,
    GuildConfigService,
    InMemoryGuildConfigRepository,
)
from mabgeek_discord.bot.member_events import (
    MemberEvent,
    MemberEventKind,
    build_member_event_message,
    render_template,
)
from mabgeek_discord.bot.service import SophiaBotService
from mabgeek_discord.panel.domain import (
    PanelValidationError,
    validate_config_update,
)
from test_panel import GUILD_OWNER, login, make_app

GUILD = 111111111111111111
WELCOME_CHANNEL = 222222222222222222
FAREWELL_CHANNEL = 333333333333333333


def join_event(**overrides):
    data = dict(
        kind=MemberEventKind.JOIN,
        guild_id=GUILD,
        guild_name="MAB GEEK",
        user_id=999,
        user_name="dohko",
        display_name="Dohko",
        avatar_url="https://cdn.discordapp.com/avatars/999/x.png",
        member_count=42,
    )
    data.update(overrides)
    return MemberEvent(**data)


def configured(**overrides):
    data = dict(
        guild_id=GUILD,
        welcome_enabled=True,
        welcome_channel_id=WELCOME_CHANNEL,
        farewell_enabled=True,
        farewell_channel_id=FAREWELL_CHANNEL,
    )
    data.update(overrides)
    return GuildConfig(**data)


def test_welcome_embed_goes_to_configured_channel_with_variables():
    message = build_member_event_message(configured(), join_event())
    assert message is not None
    assert message.channel_id == WELCOME_CHANNEL
    assert "<@999>" in message.embed["title"]
    assert "MAB GEEK" in message.embed["description"]
    assert message.embed["color"] == configured().welcome_color
    assert message.embed["thumbnail"] == {
        "url": "https://cdn.discordapp.com/avatars/999/x.png"
    }
    assert "image" not in message.embed


def test_farewell_embed_custom_text_color_and_image():
    config = configured(
        farewell_title="Tchau, {nome}",
        farewell_description="{usuario} saiu de {servidor} ({membros} membros).",
        farewell_color=0x123456,
        farewell_image_url="https://example.com/tchau.png",
    )
    message = build_member_event_message(
        config, join_event(kind=MemberEventKind.LEAVE)
    )
    assert message is not None
    assert message.channel_id == FAREWELL_CHANNEL
    assert message.embed["title"] == "Tchau, Dohko"
    assert message.embed["description"] == "<@999> saiu de MAB GEEK (42 membros)."
    assert message.embed["color"] == 0x123456
    assert message.embed["image"] == {"url": "https://example.com/tchau.png"}


def test_silence_when_disabled_without_channel_or_bot():
    assert build_member_event_message(
        configured(welcome_enabled=False), join_event()
    ) is None
    assert build_member_event_message(
        configured(welcome_channel_id=None), join_event()
    ) is None
    assert build_member_event_message(
        configured(), join_event(is_bot=True)
    ) is None
    # Padrões seguros: servidor novo não posta nada.
    assert build_member_event_message(GuildConfig(guild_id=GUILD), join_event()) is None


def test_render_template_unknown_variables_stay():
    assert render_template("{usuario} {desconhecida}", join_event()) == (
        "<@999> {desconhecida}"
    )
    assert render_template("{membros}", join_event(member_count=None)) == "?"


def test_config_round_trip_and_validation():
    config = configured(welcome_color=0xABCDEF)
    assert GuildConfig.from_dict(config.to_dict()) == config
    # JSON antigo (sem os campos novos) continua legível, com padrões.
    old = {"guild_id": GUILD, "welcome_enabled": True}
    loaded = GuildConfig.from_dict(old)
    assert loaded.welcome_channel_id is None
    assert loaded.farewell_enabled is False
    with pytest.raises(ValueError):
        configured(welcome_channel_id=-1)
    with pytest.raises(ValueError):
        configured(welcome_color=0x1000000)
    with pytest.raises(ValueError):
        configured(farewell_image_url="javascript:alert(1)")


def test_bot_service_reads_panel_config_each_event():
    repository = InMemoryGuildConfigRepository()
    guild_service = GuildConfigService(repository)
    bot = SophiaBotService(guild_service=guild_service)
    assert bot.handle_member_event(join_event()) is None  # nada configurado
    guild_service.update(
        GUILD, "MAB GEEK",
        welcome_enabled=True, welcome_channel_id=WELCOME_CHANNEL,
    )
    message = bot.handle_member_event(join_event())
    assert message is not None and message.channel_id == WELCOME_CHANNEL
    # Sem guild service (DM/global): silêncio.
    assert SophiaBotService().handle_member_event(join_event()) is None


def test_members_intent_env_flag():
    base = {"DISCORD_BOT_TOKEN": "token-de-teste"}
    assert BotConfig.from_env(base).members_intent is True
    assert BotConfig.from_env({**base, "SOPHIA_BOT_MEMBERS": "0"}).members_intent is False
    summary = BotConfig.from_env(base).safe_summary()
    assert summary["members_intent"] is True
    assert "token-de-teste" not in json.dumps(summary)


def test_panel_validation_of_event_fields():
    changes = validate_config_update({
        "welcome_enabled": True,
        "welcome_channel_id": str(WELCOME_CHANNEL),
        "welcome_color": "#2ecc71",
        "farewell_channel_id": None,
        "farewell_image_url": "https://example.com/x.png",
    })
    assert changes["welcome_channel_id"] == WELCOME_CHANNEL
    assert changes["welcome_color"] == 0x2ECC71
    assert changes["farewell_channel_id"] is None
    for bad in (
        {"welcome_channel_id": "abc"},
        {"welcome_color": "verde"},
        {"welcome_color": "#12345"},
        {"farewell_title": "x" * 257},
        {"farewell_image_url": "ftp://example.com/x.png"},
        {"farewell_enabled": "sim"},
    ):
        with pytest.raises(PanelValidationError):
            validate_config_update(bad)


def test_panel_route_saves_event_channels_for_bot(tmp_path):
    app, _transport, guild_file, _roles = make_app(tmp_path)
    cookie, csrf = login(app)
    payload = json.dumps({
        "welcome_enabled": True,
        "welcome_channel_id": str(WELCOME_CHANNEL),
        "welcome_title": "Olá, {usuario}!",
        "farewell_enabled": True,
        "farewell_channel_id": str(FAREWELL_CHANNEL),
        "farewell_color": "#e74c3c",
    }).encode()
    sem_csrf = app.handle(
        "PUT", f"/api/guilds/{GUILD_OWNER}/config", {"Cookie": cookie}, payload
    )
    assert sem_csrf.status == 403
    ok = app.handle(
        "PUT", f"/api/guilds/{GUILD_OWNER}/config",
        {"Cookie": cookie, "X-CSRF-Token": csrf}, payload,
    )
    assert ok.status == 200
    config = json.loads(ok.body)["config"]
    assert config["welcome_channel_id"] == WELCOME_CHANNEL
    assert config["farewell_channel_id"] == FAREWELL_CHANNEL
    # Persistiu no JSON compartilhado: o bot posta no canal escolhido.
    saved = json.loads(guild_file.read_text(encoding="utf-8"))
    assert saved[str(GUILD_OWNER)]["welcome_title"] == "Olá, {usuario}!"
    from mabgeek_discord.bot.guilds import JsonFileGuildConfigRepository

    bot = SophiaBotService(
        guild_service=GuildConfigService(JsonFileGuildConfigRepository(guild_file))
    )
    message = bot.handle_member_event(
        join_event(guild_id=GUILD_OWNER)
    )
    assert message is not None and message.channel_id == WELCOME_CHANNEL
    assert message.embed["title"] == "Olá, <@999>!"
