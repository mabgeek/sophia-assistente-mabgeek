"""Gerenciamento de sessões do usuário (listar/revogar/encerrar todas).

Contrato do front sem estado paralelo: bootstrap/estado/sessões vêm do
back-end; revogar exige CSRF, só alcança sessões do próprio usuário
(admin do time via users.manage), expiração rolante de 7 dias segue
valendo e revogar não apaga estado/configurações salvos.
"""

import json

from test_persistent_session import Clock, login, make_app

DAY = 24 * 60 * 60
def test_listar_revogar_e_encerrar_todas(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock)
    cookie1, csrf1 = login(app)
    cookie2, csrf2 = login(app)  # segundo dispositivo (nova sessão)
    assert cookie1 != cookie2

    listed = app.handle("GET", "/api/frontend/sessions", {"Cookie": cookie2})
    assert listed.status == 200
    body = json.loads(listed.body)
    assert body["active_count"] == 2
    assert sum(1 for s in body["sessions"] if s["current"]) == 1
    assert body["current"]["rolling_ttl_seconds"] == 7 * DAY
    assert body["revoke_all_url"] == "/api/frontend/sessions/revoke-all"
    other = next(s for s in body["sessions"] if not s["current"])

    # Sem CSRF não revoga.
    denied = app.handle("DELETE", f"/api/frontend/sessions/{other['id']}",
                        {"Cookie": cookie2})
    assert denied.status == 403

    revoked = app.handle(
        "DELETE", f"/api/frontend/sessions/{other['id']}",
        {"Cookie": cookie2, "X-CSRF-Token": csrf2})
    assert revoked.status == 200
    assert json.loads(revoked.body)["current"] is False
    # O dispositivo revogado perde o acesso; o atual continua.
    assert app.handle("GET", "/api/me", {"Cookie": cookie1}).status == 401
    assert app.handle("GET", "/api/me", {"Cookie": cookie2}).status == 200

    # Referência inexistente/de outro usuário: 404 sem vazar existência.
    missing = app.handle(
        "DELETE", "/api/frontend/sessions/" + "0" * 32,
        {"Cookie": cookie2, "X-CSRF-Token": csrf2})
    assert missing.status == 404

    cookie3, _csrf3 = login(app)
    # Encerrar todas mantendo a atual.
    result = app.handle(
        "POST", "/api/frontend/sessions/revoke-all",
        {"Cookie": cookie2, "X-CSRF-Token": csrf2},
        json.dumps({"keep_current": True}).encode())
    assert result.status == 200
    payload = json.loads(result.body)
    assert payload["revoked"] == 1 and payload["kept_current"] is True
    assert app.handle("GET", "/api/me", {"Cookie": cookie3}).status == 401
    assert app.handle("GET", "/api/me", {"Cookie": cookie2}).status == 200

    # Encerrar todas incluindo a atual limpa o cookie.
    result = app.handle(
        "POST", "/api/frontend/sessions/revoke-all",
        {"Cookie": cookie2, "X-CSRF-Token": csrf2},
        json.dumps({"keep_current": False}).encode())
    assert result.status == 200
    assert json.loads(result.body)["current_revoked"] is True
    assert any("Max-Age=0" in c for c in result.set_cookies)
    assert app.handle("GET", "/api/me", {"Cookie": cookie2}).status == 401


def test_bootstrap_expoe_contrato_e_estado_sobrevive_revogacao(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock)
    cookie, csrf = login(app)
    saved = app.handle(
        "PUT", "/api/frontend/state",
        {"Cookie": cookie, "X-CSRF-Token": csrf},
        json.dumps({"theme": "dark", "locale": "en-US"}).encode())
    assert saved.status == 200

    bootstrap = app.handle("GET", "/api/frontend/bootstrap", {"Cookie": cookie})
    assert bootstrap.status == 200
    body = json.loads(bootstrap.body)
    assert body["auth"]["sessions_url"] == "/api/frontend/sessions"
    assert body["auth"]["state_url"] == "/api/frontend/state"
    assert body["sessions"]["active_count"] == 1
    assert body["state"]["preferences"] == {"theme": "dark", "locale": "en-US"}
    assert body["persistence"]["local_draft_recovery"] is False

    current = body["sessions"]["current"]
    revoked = app.handle(
        "DELETE", f"/api/frontend/sessions/{current['id']}",
        {"Cookie": cookie, "X-CSRF-Token": csrf})
    assert revoked.status == 200
    assert json.loads(revoked.body)["current"] is True

    # Novo login: estado salvo continua (revogar não apaga configurações).
    cookie2, _ = login(app)
    state = app.handle("GET", "/api/frontend/state", {"Cookie": cookie2})
    assert json.loads(state.body)["state"]["preferences"] == {
        "theme": "dark", "locale": "en-US"}


def test_sessao_expirada_nao_lista_e_auditoria_registra(tmp_path):
    clock = Clock()
    app, _ = make_app(tmp_path, clock)
    cookie, csrf = login(app)
    clock.advance(8 * DAY)  # passou da janela rolante sem uso
    listed = app.handle("GET", "/api/frontend/sessions", {"Cookie": cookie})
    assert listed.status == 401

    cookie2, csrf2 = login(app)
    app.handle("POST", "/api/frontend/sessions/revoke-all",
               {"Cookie": cookie2, "X-CSRF-Token": csrf2},
               json.dumps({"keep_current": False}).encode())
    events = app._panel.admin_events("0", authorized=True)
    actions = [event["action"] for event in events]
    assert "auth.sessions_revoked" in actions
