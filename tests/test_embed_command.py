"""Comando de embed (!embed e /embed) + toggle de comandos por guild_id."""

import json

import pytest
from test_panel import GUILD_MEMBER, GUILD_OWNER, login, make_app

from mabgeek_discord.bot.commands import validate_disabled_commands
from mabgeek_discord.bot.domain import IncomingMessage, parse_command
from mabgeek_discord.bot.embed_command import EmbedCommandError, parse_embed_args
from mabgeek_discord.bot.guilds import (
    GuildConfig,
    GuildConfigService,
    InMemoryGuildConfigRepository,
)
from mabgeek_discord.bot.service import SophiaBotService

GUILD = 111


def _service():
    guilds = GuildConfigService(InMemoryGuildConfigRepository())
    return SophiaBotService(guild_service=guilds), guilds


def test_parse_embed_completo():
    spec = parse_embed_args(
        "Aviso | Manutenção hoje | cor: #ff0000 | imagem: https://exemplo.com/a.png "
        "| rodapé: Equipe MabGeek | imagem do rodapé: https://exemplo.com/logo.png "
        "| campo: Quando=20h inline | campo: Onde=#avisos")
    embed = spec.to_embed_dict()
    assert embed["title"] == "Aviso"
    assert embed["description"] == "Manutenção hoje"
    assert embed["color"] == 0xFF0000
    assert embed["image"] == {"url": "https://exemplo.com/a.png"}
    assert embed["footer"] == {
        "text": "Equipe MabGeek", "icon_url": "https://exemplo.com/logo.png"}
    assert embed["fields"] == [
        {"name": "Quando", "value": "20h", "inline": True},
        {"name": "Onde", "value": "#avisos", "inline": False},
    ]


def test_parse_embed_erros_claros():
    for args in ("", "Título | cor: roxo-azulado", "Título | imagem: ftp://x",
                 "Título | campo: sem-igual", "x" * 257):
        with pytest.raises(EmbedCommandError):
            parse_embed_args(args)
    assert parse_embed_args("Só título | cor: azul").color == 0x5865F2


def test_embed_exige_permissao_e_servidor():
    service, _guilds = _service()
    sem_permissao = service.handle_message(
        IncomingMessage("!embed Oi", guild_id=GUILD))
    assert "permissão" in sem_permissao.text and sem_permissao.embed is None
    dm = service.handle_message(
        IncomingMessage("!embed Oi", author_can_manage_messages=True))
    assert "servidor" in dm.text
    ok = service.handle_message(IncomingMessage(
        "!embed Oi | desc", guild_id=GUILD, author_can_manage_guild=True))
    assert ok.embed["title"] == "Oi"
    assert parse_command("!embed Oi").value == "embed"


def test_slash_embed_mesma_regra():
    service, _guilds = _service()
    reply = service.handle_embed_command(
        guild_id=GUILD, can_manage=True,
        spec_kwargs={"title": "Oi", "color": "#00ff00"})
    assert reply.embed["color"] == 0x00FF00
    negado = service.handle_embed_command(
        guild_id=GUILD, can_manage=False, spec_kwargs={"title": "Oi"})
    assert "permissão" in negado.text


def test_toggle_por_comando_o_bot_respeita():
    service, guilds = _service()
    guilds.update(GUILD, "MAB", disabled_commands=["embed", "ping"])
    assert service.handle_message(IncomingMessage("!ping", guild_id=GUILD)) is None
    assert service.handle_message(IncomingMessage(
        "!embed Oi", guild_id=GUILD, author_can_manage_messages=True)) is None
    assert service.handle_embed_command(
        guild_id=GUILD, can_manage=True, spec_kwargs={"title": "Oi"}) is None
    # Outro servidor não é afetado; status segue ligado neste.
    assert service.handle_message(IncomingMessage("!ping", guild_id=222)) is not None
    assert service.handle_message(IncomingMessage("!status", guild_id=GUILD)) is not None
    with pytest.raises(ValueError):
        validate_disabled_commands(["comando-inventado"])
    config = GuildConfig.from_dict(
        {**GuildConfig(guild_id=GUILD).to_dict(), "disabled_commands": ["ping"]})
    assert config.disabled_commands == ("ping",)
    assert config.to_dict()["disabled_commands"] == ["ping"]


def test_api_comandos_catalogo_toggle_csrf_e_rbac(tmp_path):
    app, *_ = make_app(tmp_path)
    assert app.handle("GET", f"/api/guilds/{GUILD_OWNER}/commands").status == 401
    cookie, csrf = login(app)
    response = app.handle(
        "GET", f"/api/guilds/{GUILD_OWNER}/commands", {"Cookie": cookie})
    assert response.status == 200
    body = json.loads(response.body)
    assert body["guild_id"] == str(GUILD_OWNER)
    commands = {item["id"]: item for item in body["commands"]}
    assert set(commands) == {"ping", "status", "help", "embed"}
    assert all(item["enabled"] for item in commands.values())
    assert commands["embed"]["usage"].startswith("!embed")

    # PUT sem CSRF: 403. Com CSRF: desliga só o embed neste guild.
    sem_csrf = app.handle(
        "PUT", f"/api/guilds/{GUILD_OWNER}/commands", {"Cookie": cookie},
        json.dumps({"command": "embed", "enabled": False}).encode())
    assert sem_csrf.status == 403
    response = app.handle(
        "PUT", f"/api/guilds/{GUILD_OWNER}/commands",
        {"Cookie": cookie, "X-CSRF-Token": csrf},
        json.dumps({"command": "embed", "enabled": False}).encode())
    assert response.status == 200
    body = json.loads(response.body)
    assert body["disabled_commands"] == ["embed"]
    assert {c["id"]: c["enabled"] for c in body["commands"]}["embed"] is False

    # Comando inventado: 400. Guild sem RBAC: 403.
    invalido = app.handle(
        "PUT", f"/api/guilds/{GUILD_OWNER}/commands",
        {"Cookie": cookie, "X-CSRF-Token": csrf},
        json.dumps({"command": "nada", "enabled": True}).encode())
    assert invalido.status == 400
    sem_rbac = app.handle(
        "GET", f"/api/guilds/{GUILD_MEMBER}/commands", {"Cookie": cookie})
    assert sem_rbac.status == 403

    # Lista completa também funciona (religa tudo).
    response = app.handle(
        "PUT", f"/api/guilds/{GUILD_OWNER}/commands",
        {"Cookie": cookie, "X-CSRF-Token": csrf},
        json.dumps({"disabled_commands": []}).encode())
    assert json.loads(response.body)["disabled_commands"] == []


def test_mencao_so_responde_no_canal_configurado():
    service, guilds = _service()
    mention = IncomingMessage("oi Sophia", mentions_bot=True, guild_id=GUILD,
                              channel_id=999)
    assert service.handle_message(mention) is None  # padrão: sem spam
    guilds.update(GUILD, "MAB", mention_channel_id=999)
    assert service.handle_message(mention) is not None
    outro = IncomingMessage("oi Sophia", mentions_bot=True, guild_id=GUILD,
                            channel_id=888)
    assert service.handle_message(outro) is None
    # Comando com prefixo segue funcionando em qualquer canal.
    assert service.handle_message(
        IncomingMessage("!ping", guild_id=GUILD, channel_id=888)) is not None


def test_help_cooldown_e_canal_de_comandos():
    now = [1000.0]
    guilds = GuildConfigService(InMemoryGuildConfigRepository())
    service = SophiaBotService(guild_service=guilds, clock=lambda: now[0])
    guilds.update(GUILD, "MAB", mention_channel_id=999)
    fora = service.handle_message(
        IncomingMessage("!help", guild_id=GUILD, channel_id=888))
    assert "<#999>" in fora.text  # curta, aponta o canal de comandos
    # Cooldown: repetir no mesmo canal silencia; outro canal responde.
    assert service.handle_message(
        IncomingMessage("!help", guild_id=GUILD, channel_id=888)) is None
    dentro = service.handle_message(
        IncomingMessage("!help", guild_id=GUILD, channel_id=999))
    assert "!embed" in dentro.text  # ajuda completa só no canal certo
    assert service.handle_help_command(guild_id=GUILD, channel_id=999) is None
    now[0] += 31
    assert service.handle_help_command(guild_id=GUILD, channel_id=999) is not None
