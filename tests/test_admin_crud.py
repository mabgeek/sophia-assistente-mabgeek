"""CRUD da administração do time: usuários, perfis, permissões, funcionalidades."""

import json

from test_admin_area import make_app


def _login(app, username, password):
    resp = app.handle("POST", "/api/admin/login", body=json.dumps(
        {"username": username, "password": password}).encode())
    assert resp.status == 200, resp.body
    cookie = resp.set_cookies[0].split(";", 1)[0]
    return cookie, json.loads(resp.body)


def _admin_app(tmp_path):
    app, audit = make_app(tmp_path, admin_ids=frozenset())
    app._panel.create_admin_user("dohko", "senha-forte-123",
                                 created_by="teste", profile="admin")
    cookie, data = _login(app, "dohko", "senha-forte-123")
    headers = {"Cookie": cookie, "X-CSRF-Token": data["csrf_token"]}
    return app, audit, headers


def _call(app, method, path, headers, payload=None):
    return app.handle(method, path, headers,
                      json.dumps(payload).encode() if payload is not None else b"")


def test_crud_profiles_permissions_features(tmp_path):
    app, audit, headers = _admin_app(tmp_path)
    # Catálogo padrão semeado e listável.
    profiles = json.loads(_call(app, "GET", "/api/admin/profiles", headers).body)
    assert "admin" in [p["id"] for p in profiles["profiles"]]
    features = json.loads(_call(app, "GET", "/api/admin/features", headers).body)
    assert "users.manage" in [f["id"] for f in features["features"]]

    # Criar funcionalidade -> permissão -> perfil -> usuário com o perfil.
    created = _call(app, "POST", "/api/admin/features", headers,
                    {"id": "reports.view", "name": "Ver relatórios"})
    assert created.status == 201
    assert _call(app, "POST", "/api/admin/features", headers,
                 {"id": "reports.view", "name": "Duplicada"}).status == 400
    assert _call(app, "POST", "/api/admin/permissions", headers,
                 {"id": "reports.view", "name": "Relatórios",
                  "feature_ids": ["reports.view", "nao.existe"]}).status == 400
    assert _call(app, "POST", "/api/admin/permissions", headers,
                 {"id": "reports.view", "name": "Relatórios",
                  "feature_ids": ["reports.view"]}).status == 201
    assert _call(app, "POST", "/api/admin/profiles", headers,
                 {"id": "analista", "name": "Analista",
                  "permission_ids": ["reports.view", "events.view"]}).status == 201
    assert _call(app, "POST", "/api/admin/users", headers,
                 {"username": "ana", "password": "senha-forte-ana",
                  "profile": "analista"}).status == 201
    _, ana = _login(app, "ana", "senha-forte-ana")
    assert ana["permissions"] == ["events.view", "reports.view"]

    # Editar: código imutável, nome/vínculos mudam e valem no próximo login.
    assert _call(app, "PUT", "/api/admin/profiles/analista", headers,
                 {"id": "outro", "name": "Analista"}).status == 400
    updated = _call(app, "PUT", "/api/admin/profiles/analista", headers,
                    {"name": "Analista de dados",
                     "permission_ids": ["reports.view"]})
    assert updated.status == 200
    assert json.loads(updated.body)["profile"]["name"] == "Analista de dados"
    _, ana = _login(app, "ana", "senha-forte-ana")
    assert ana["permissions"] == ["reports.view"]
    assert _call(app, "PUT", "/api/admin/features/nao.existe", headers,
                 {"name": "x"}).status == 404

    # Excluir com guarda de referência.
    assert _call(app, "DELETE", "/api/admin/features/reports.view",
                 headers).status == 400
    assert _call(app, "DELETE", "/api/admin/permissions/reports.view",
                 headers).status == 400
    assert _call(app, "DELETE", "/api/admin/profiles/analista",
                 headers).status == 400
    assert _call(app, "DELETE", "/api/admin/users/ana", headers).status == 200
    assert _call(app, "DELETE", "/api/admin/profiles/analista",
                 headers).status == 200
    assert _call(app, "DELETE", "/api/admin/permissions/reports.view",
                 headers).status == 200
    assert _call(app, "DELETE", "/api/admin/features/reports.view",
                 headers).status == 200
    actions = [e.action for e in audit.list_recent(limit=50)]
    for action in ("admin.feature_created", "admin.permission_created",
                   "admin.profile_created", "admin.profile_updated",
                   "admin.profile_deleted"):
        assert action in actions


def test_crud_requires_users_manage_and_csrf(tmp_path):
    app, _, headers = _admin_app(tmp_path)
    app._panel.create_admin_user("operador", "senha-forte-456",
                                 created_by="dohko", profile="operator")
    cookie, data = _login(app, "operador", "senha-forte-456")
    op_headers = {"Cookie": cookie, "X-CSRF-Token": data["csrf_token"]}
    for kind in ("users", "profiles", "permissions", "features"):
        assert _call(app, "GET", f"/api/admin/{kind}", op_headers).status == 403
    # Sem CSRF, mutação do admin é recusada.
    assert _call(app, "POST", "/api/admin/features",
                 {"Cookie": headers["Cookie"]},
                 {"id": "x.view", "name": "X"}).status == 403
    assert _call(app, "GET", "/api/admin/profiles", {}).status == 401


def test_user_guards_self_and_last_admin(tmp_path):
    app, _, headers = _admin_app(tmp_path)
    # Não exclui a si mesmo nem o último administrador ativo.
    assert _call(app, "DELETE", "/api/admin/users/dohko", headers).status == 400
    assert _call(app, "PUT", "/api/admin/users/dohko", headers,
                 {"disabled": True}).status == 400
    assert _call(app, "PUT", "/api/admin/users/dohko", headers,
                 {"profile": "viewer"}).status == 400
    # Com outro administrador, editar usuário (perfil/senha) funciona.
    assert _call(app, "POST", "/api/admin/users", headers,
                 {"username": "cleo", "password": "senha-forte-cleo",
                  "profile": "admin"}).status == 201
    updated = _call(app, "PUT", "/api/admin/users/cleo", headers,
                    {"profile": "operator", "password": "senha-nova-cleo-1"})
    assert updated.status == 200
    assert "pbkdf2" not in updated.body
    _login(app, "cleo", "senha-nova-cleo-1")
    assert _call(app, "DELETE", "/api/admin/users/cleo", headers).status == 200
