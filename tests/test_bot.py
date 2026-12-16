"""Testes do bot online (Gateway) — fakes, sem rede e sem token real."""

import json

import pytest

from mabgeek_discord.bot.config import BotConfig
from mabgeek_discord.bot.domain import BotCommand, IncomingMessage, parse_command
from mabgeek_discord.bot.roles import (
    InMemoryRoleBindingRepository,
    RoleBinding,
    RoleToggleService,
    ToggleAction,
    UnknownCustomIdError,
    is_button_role_custom_id,
)
from mabgeek_discord.bot.service import SophiaBotService
from mabgeek_discord.client import MissingTokenError


def make_service() -> SophiaBotService:
    repo = InMemoryRoleBindingRepository([RoleBinding("sophia:role:eventos", 42, "Eventos")])
    return SophiaBotService(prefix="!", role_service=RoleToggleService(repo))


# --- domínio / comandos -------------------------------------------------------

def test_parse_command_variants():
    assert parse_command("!ping") is BotCommand.PING
    assert parse_command("!status agora") is BotCommand.STATUS
    assert parse_command("!ajuda") is BotCommand.HELP
    assert parse_command("<@123> !ping") is BotCommand.PING
    assert parse_command("ping") is None
    assert parse_command("!desconhecido") is None
    assert parse_command("") is None


def test_service_ping_status_help_and_mention():
    svc = make_service()
    assert "Pong" in svc.handle_message(IncomingMessage("!ping"), latency_ms=12).text
    status = svc.handle_message(IncomingMessage("!status"), guild_count=1, latency_ms=12)
    assert "online" in status.text and "Servidores: 1" in status.text
    assert "!ping" in svc.handle_message(IncomingMessage("!help")).text
    # Menção em outro canal (a ajuda tem cooldown por canal).
    assert "!ping" in svc.handle_message(
        IncomingMessage("oi Sophia", mentions_bot=True, channel_id=42)).text


def test_service_ignores_bots_and_plain_messages():
    svc = make_service()
    assert svc.handle_message(IncomingMessage("!ping", author_is_bot=True)) is None
    assert svc.handle_message(IncomingMessage("conversa normal")) is None


# --- button roles -------------------------------------------------------------

def test_button_role_toggle_add_and_remove():
    svc = make_service()
    added = svc.handle_button("sophia:role:eventos", [])
    assert added.action is ToggleAction.ADDED and added.updated_role_ids == frozenset({42})
    removed = svc.handle_button("sophia:role:eventos", [42, 7])
    assert removed.action is ToggleAction.REMOVED and removed.updated_role_ids == frozenset({7})


def test_button_role_unknown_and_foreign_custom_id():
    svc = make_service()
    with pytest.raises(UnknownCustomIdError):
        svc.handle_button("sophia:role:sem-cargo", [])
    assert svc.handle_button("outro:botao", []) is None
    assert svc.handle_button(None, []) is None
    assert is_button_role_custom_id("sophia:role:eventos")
    assert not is_button_role_custom_id("sophia:role:Inválido!")


# --- configuração -------------------------------------------------------------

def test_config_requires_token_and_never_leaks_it():
    with pytest.raises(MissingTokenError):
        BotConfig.from_env({})
    config = BotConfig.from_env({"DISCORD_BOT_TOKEN": "token-de-teste-fake"})
    assert config.prefix == "!" and config.message_content_intent is True
    assert "token-de-teste-fake" not in json.dumps(config.safe_summary())


def test_config_env_overrides_and_prefix_validation():
    config = BotConfig.from_env({
        "DISCORD_BOT_TOKEN": "fake",
        "SOPHIA_BOT_PREFIX": "?",
        "SOPHIA_BOT_MESSAGE_CONTENT": "0",
    })
    assert config.prefix == "?" and config.message_content_intent is False
    with pytest.raises(ValueError):
        BotConfig.from_env({"DISCORD_BOT_TOKEN": "fake", "SOPHIA_BOT_PREFIX": "muito-longo"})


# --- CLI / adaptador ----------------------------------------------------------

def test_cli_bot_check(monkeypatch, capsys):
    from mabgeek_discord.cli import main

    monkeypatch.setenv("DISCORD_BOT_TOKEN", "token-de-teste-fake")
    code = main(["bot", "--check"])
    out = json.loads(capsys.readouterr().out)
    assert out["bot"] == "config-ok" and out["token_defined"] is True
    assert "token-de-teste-fake" not in json.dumps(out)
    assert code in (0, 1)  # 1 apenas se discord.py não estiver instalado


def test_cli_bot_check_without_token(monkeypatch, capsys):
    from mabgeek_discord.cli import main

    monkeypatch.delenv("DISCORD_BOT_TOKEN", raising=False)
    assert main(["bot", "--check"]) == 1
    assert "DISCORD_BOT_TOKEN" in capsys.readouterr().err


def test_adapter_intents_are_minimal():
    discord = pytest.importorskip("discord")
    from mabgeek_discord.bot.adapter import build_client, intents_for

    config = BotConfig.from_env({"DISCORD_BOT_TOKEN": "fake"})
    intents = intents_for(config)
    assert intents.guilds and intents.guild_messages and intents.message_content
    assert intents.members and not intents.presences  # entrada/saída de membros
    client = build_client(config, service=make_service())  # constrói, não conecta
    assert isinstance(client, discord.Client)
