"""Testes multi-servidor: convite OAuth2 + config por guild — sem rede/token."""

import asyncio
import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest

from mabgeek_discord.bot.config import BotConfig
from mabgeek_discord.bot.domain import IncomingMessage
from mabgeek_discord.bot.guilds import (
    GuildConfig,
    GuildConfigService,
    InMemoryGuildConfigRepository,
    JsonFileGuildConfigRepository,
)
from mabgeek_discord.bot.invite import (
    ADMINISTRATOR,
    DEFAULT_PERMISSIONS,
    BotPermission,
    build_invite_url,
    create_invite_link,
    permission_details,
)
from mabgeek_discord.bot.roles import (
    InMemoryRoleBindingRepository,
    RoleBinding,
    RoleToggleService,
)
from mabgeek_discord.bot.service import SophiaBotService

CLIENT_ID = "123456789012345678"  # fake, só formato


def make_guild_service() -> tuple[GuildConfigService, InMemoryGuildConfigRepository]:
    repo = InMemoryGuildConfigRepository()
    return GuildConfigService(repo, default_prefix="!"), repo


def make_service(guild_service: GuildConfigService | None = None) -> SophiaBotService:
    roles = InMemoryRoleBindingRepository([RoleBinding("sophia:role:eventos", 42, "Eventos")])
    return SophiaBotService(
        prefix="!", role_service=RoleToggleService(roles), guild_service=guild_service
    )


# --- link de convite ----------------------------------------------------------

def test_invite_url_scopes_and_minimal_permissions():
    url = build_invite_url(CLIENT_ID)
    parsed = urlparse(url)
    assert parsed.scheme == "https" and parsed.netloc == "discord.com"
    assert parsed.path == "/oauth2/authorize"
    query = parse_qs(parsed.query)
    assert query["client_id"] == [CLIENT_ID]
    assert query["scope"] == ["bot applications.commands"]
    permissions = int(query["permissions"][0])
    assert permissions == int(DEFAULT_PERMISSIONS)
    assert not permissions & ADMINISTRATOR  # nunca Administrator
    assert BotPermission.MANAGE_ROLES in DEFAULT_PERMISSIONS  # button roles
    assert BotPermission.SEND_MESSAGES in DEFAULT_PERMISSIONS


def test_invite_rejects_administrator_and_bad_client_id():
    with pytest.raises(ValueError):
        build_invite_url(CLIENT_ID, permissions=BotPermission(ADMINISTRATOR))
    for bad in ("", "abc", "123", "12345678901234567890123"):
        with pytest.raises(ValueError):
            create_invite_link(bad)


def test_invite_link_dict_has_no_secret_and_details():
    invite = create_invite_link(CLIENT_ID)
    data = invite.to_dict()
    assert data["invite_url"].startswith("https://discord.com/oauth2/authorize?")
    assert "manage_roles" in data["permission_names"]
    assert all(detail.reason_pt_br for detail in permission_details())


def test_cli_invite_url_from_env_and_arg(monkeypatch, capsys):
    from mabgeek_discord.cli import main

    monkeypatch.setenv("DISCORD_CLIENT_ID", CLIENT_ID)
    monkeypatch.delenv("DISCORD_BOT_TOKEN", raising=False)  # não precisa de token
    assert main(["invite-url"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["client_id"] == CLIENT_ID
    assert "scope=bot%20applications.commands" in out["invite_url"]
    assert main(["invite-url", "--client-id", CLIENT_ID]) == 0


def test_cli_invite_url_without_client_id(monkeypatch, capsys):
    from mabgeek_discord.cli import main

    monkeypatch.delenv("DISCORD_CLIENT_ID", raising=False)
    assert main(["invite-url"]) == 1
    assert "DISCORD_CLIENT_ID" in capsys.readouterr().err
    monkeypatch.setenv("DISCORD_CLIENT_ID", "invalido")
    assert main(["invite-url"]) == 1


# --- configuração por servidor ------------------------------------------------

def test_new_guild_gets_safe_defaults():
    service, _ = make_guild_service()
    config = service.on_guild_join(111, "Servidor Novo")
    assert config.prefix == "!" and config.active is True
    assert config.commands_enabled and config.mention_reply_enabled
    assert config.welcome_enabled is False  # sem mensagem automática


def test_guild_join_is_idempotent_and_preserves_preferences():
    service, _ = make_guild_service()
    service.on_guild_join(111, "A")
    service.set_prefix(111, "?")
    again = service.on_guild_join(111, "A")
    assert again.prefix == "?"  # não sobrescreve


def test_guild_remove_marks_inactive_and_rejoin_reactivates():
    service, _ = make_guild_service()
    service.on_guild_join(111, "A")
    service.set_prefix(111, "?")
    removed = service.on_guild_remove(111)
    assert removed is not None and removed.active is False
    assert service.list_active() == []
    back = service.on_guild_join(111, "A")
    assert back.active is True and back.prefix == "?"  # preferências voltam
    assert service.on_guild_remove(999) is None  # servidor desconhecido: ok


def test_guild_configs_are_isolated_per_guild(tmp_path):
    path = tmp_path / "guild_configs.json"
    repo = JsonFileGuildConfigRepository(path)
    service = GuildConfigService(repo)
    service.on_guild_join(111, "A")
    service.on_guild_join(222, "B")
    service.set_prefix(222, "s!")
    # relê do disco: persistiu, isolado por guild_id
    reloaded = JsonFileGuildConfigRepository(path)
    assert reloaded.get(111).prefix == "!"
    assert reloaded.get(222).prefix == "s!"
    assert [c.guild_id for c in reloaded.list_all()] == [111, 222]
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert set(raw) == {"111", "222"}


def test_guild_config_validation_and_corrupt_file(tmp_path):
    with pytest.raises(ValueError):
        GuildConfig(guild_id=0)
    with pytest.raises(ValueError):
        GuildConfig(guild_id=1, prefix="muito-longo")
    broken = tmp_path / "guild_configs.json"
    broken.write_text("{quebrado", encoding="utf-8")
    with pytest.raises(ValueError, match="inválido"):
        JsonFileGuildConfigRepository(broken)


# --- service respeitando a config de cada servidor ----------------------------

def test_service_uses_per_guild_prefix():
    guilds, _ = make_guild_service()
    guilds.on_guild_join(111, "A")
    guilds.on_guild_join(222, "B")
    guilds.set_prefix(222, "?")
    svc = make_service(guilds)
    assert svc.handle_message(IncomingMessage("!ping", guild_id=111)) is not None
    assert svc.handle_message(IncomingMessage("!ping", guild_id=222)) is None
    assert svc.handle_message(IncomingMessage("?ping", guild_id=222)) is not None
    assert svc.handle_message(IncomingMessage("!ping")) is not None  # DM: global


def test_service_respects_disabled_features_per_guild():
    guilds, repo = make_guild_service()
    guilds.on_guild_join(111, "A")
    repo.save(GuildConfig(
        guild_id=111, commands_enabled=False,
        mention_reply_enabled=False, button_roles_enabled=False,
    ))
    svc = make_service(guilds)
    assert svc.handle_message(IncomingMessage("!ping", guild_id=111)) is None
    assert svc.handle_message(IncomingMessage("oi", mentions_bot=True, guild_id=111)) is None
    assert svc.handle_button("sophia:role:eventos", [], guild_id=111) is None
    # outro servidor segue normal
    assert svc.handle_message(IncomingMessage("!ping", guild_id=222)) is not None
    assert svc.handle_button("sophia:role:eventos", [], guild_id=222) is not None


def test_service_without_guild_service_keeps_old_behavior():
    svc = make_service(None)
    assert svc.handle_message(IncomingMessage("!ping", guild_id=111)) is not None
    assert svc.handle_guild_join(111, "A") is None
    assert svc.sync_known_guilds([(111, "A")]) == 0


def test_config_guild_configs_file_from_env():
    config = BotConfig.from_env({"DISCORD_BOT_TOKEN": "fake"})
    assert config.guild_configs_file == "guild_configs.json"
    custom = BotConfig.from_env({
        "DISCORD_BOT_TOKEN": "fake",
        "SOPHIA_GUILD_CONFIGS_FILE": "/tmp/guilds.json",
    })
    assert custom.safe_summary()["guild_configs_file"] == "/tmp/guilds.json"


# --- adaptador: eventos de entrada/saída --------------------------------------

def test_adapter_guild_join_remove_events():
    pytest.importorskip("discord")
    from mabgeek_discord.bot.adapter import build_client

    guilds, repo = make_guild_service()
    config = BotConfig.from_env({"DISCORD_BOT_TOKEN": "fake"})
    client = build_client(config, service=make_service(guilds))
    fake_guild = SimpleNamespace(id=555, name="Servidor Teste")
    asyncio.run(client.on_guild_join(fake_guild))
    assert repo.get(555) is not None and repo.get(555).active is True
    asyncio.run(client.on_guild_remove(fake_guild))
    assert repo.get(555).active is False
