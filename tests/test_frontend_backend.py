"""Contrato back-end ↔ front-end da Rebeca (PR nº 31), por guild_id."""

import json

import pytest
from test_panel import GUILD_ABSENT, GUILD_MEMBER, GUILD_OWNER, login, make_app

from mabgeek_discord.sso import SsoConfig


def _get(app, path, cookie):
    response = app.handle("GET", path, {"Cookie": cookie})
    return response.status, json.loads(response.body)


def test_bootstrap_exige_login_e_devolve_guilds_e_modulos(tmp_path):
    app, *_ = make_app(tmp_path)
    unauthorized = app.handle("GET", "/api/frontend/bootstrap")
    assert unauthorized.status == 401
    # 0.8.4 fail-closed: 401 sinaliza auth.configured sem segredo.
    assert json.loads(unauthorized.body)["auth"]["configured"] is True
    # CTA final público: convite do bot sem sessão (bot+commands, Administrator).
    invite = json.loads(unauthorized.body)["invite_url"]
    assert invite.startswith("https://discord.com/oauth2/authorize?")
    assert "scope=bot%20applications.commands" in invite
    assert "permissions=8" in invite  # permitir tudo
    assert json.loads(unauthorized.body)["auth"]["invite_url"] == invite
    cookie, csrf = login(app)
    status, body = _get(app, "/api/frontend/bootstrap", cookie)
    assert status == 200
    assert body["demo"] is False
    assert body["user"]["username"] == "dohko"
    assert body["csrf_token"] == csrf
    assert body["auth"]["configured"] is True
    assert body["auth"]["scopes"] == ["identify", "guilds"]
    assert "bot" not in body["auth"]["scopes"]
    guild_ids = {guild["id"] for guild in body["guilds"]}
    assert str(GUILD_OWNER) in guild_ids
    assert str(GUILD_MEMBER) not in guild_ids  # só membro: fora do RBAC
    modules = {module["id"]: module for module in body["modules"]}
    assert modules["comunidade"]["status"] == "implemented"
    for module_id in ("moderacao", "suporte", "conteudo", "voz"):
        assert modules[module_id]["status"] == "implemented"
    assert modules["plano"]["status"] == "not_implemented"


def test_modulo_implementado_traz_dado_real_do_guild(tmp_path):
    app, *_ = make_app(tmp_path)
    cookie, _csrf = login(app)
    status, body = _get(
        app, f"/api/guilds/{GUILD_OWNER}/modules/visao-geral", cookie)
    assert status == 200
    assert body["demo"] is False
    assert body["guild_id"] == str(GUILD_OWNER)
    assert body["data"]["config"]["guild_id"] == GUILD_OWNER
    assert body["data"]["reaction_role_panels_total"] == 0

    status, body = _get(
        app, f"/api/guilds/{GUILD_OWNER}/modules/engajamento", cookie)
    assert status == 200
    assert body["data"]["welcome_enabled"] is False  # padrão seguro real


def test_modulo_sem_backend_nao_inventa_dado(tmp_path):
    app, *_ = make_app(tmp_path)
    cookie, _csrf = login(app)
    # Voz tem back-end de configuração: padrão desligado, sem dado inventado.
    status, body = _get(app, f"/api/guilds/{GUILD_OWNER}/modules/voz", cookie)
    assert status == 200
    assert body["data"]["config"]["enabled"] is False
    assert body["data"]["capabilities"]["temporary_channels"] == "config_only"

    status, body = _get(app, f"/api/guilds/{GUILD_OWNER}/modules/plano", cookie)
    assert status == 200
    assert body["data"]["subscription"] is None  # sem assinatura fictícia
    prices = {plan["price_brl"] for plan in body["data"]["catalog"]}
    assert prices == {"34.99", "59.99"}


def test_modulo_respeita_rbac_por_guild(tmp_path):
    app, *_ = make_app(tmp_path)
    cookie, _csrf = login(app)
    # Administrável, mas Sophia ausente: 403. Só membro: 403. Inexistente: 404.
    status, _ = _get(app, f"/api/guilds/{GUILD_ABSENT}/modules/conta", cookie)
    assert status == 403
    status, _ = _get(app, f"/api/guilds/{GUILD_MEMBER}/modules/conta", cookie)
    assert status == 403
    status, _ = _get(app, f"/api/guilds/{GUILD_OWNER}/modules/nada", cookie)
    assert status == 404


def test_sso_recusa_escopo_bot_no_login():
    base = dict(client_id="1", client_secret="x", session_secret="y")
    with pytest.raises(ValueError, match="bot"):
        SsoConfig(**base, scopes=("identify", "bot"))
    with pytest.raises(ValueError):
        SsoConfig(**base, scopes=("guilds",))  # identify é obrigatório
    assert SsoConfig(**base, scopes=("identify",)).scopes == ("identify",)


def test_auth_configured_fail_closed_com_placeholder():
    base = dict(client_secret="x", session_secret="y",
                redirect_uri="http://localhost:8082/auth/discord/callback")
    assert SsoConfig(client_id="123456789", **base).configured is True
    assert SsoConfig(client_id="PENDENTE_CONFIGURAR", **base).configured is False
    assert SsoConfig(client_id="123456789", **{
        **base, "redirect_uri": "http://localhost:8081/outro"}).configured is False
