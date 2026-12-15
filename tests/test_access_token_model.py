"""Modelo empresa/categoria/menu/token rolante de 7 dias (Sr. Cléo)."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from mabgeek_discord.bot.registry import (
    AccessTokenError,
    AccessTokenService,
    ApplicationUser,
    Category,
    Company,
    Feature,
    InMemoryAccessTokenRepository,
    InMemoryApplicationUserRepository,
    InMemoryCategoryRepository,
    InMemoryCompanyRepository,
    InMemoryFeatureRepository,
    InMemoryMenuRepository,
    InMemoryPermissionRepository,
    InMemoryProfileRepository,
    InMemorySubFeatureRepository,
    Menu,
    Permission,
    Profile,
    SubFeature,
    hash_access_token,
)
from test_admin_area import make_app

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
DISCORD_ID = "123456789012345678"


def _service():
    companies = InMemoryCompanyRepository([Company("mabgeek", "MabGeek")])
    users = InMemoryApplicationUserRepository([
        ApplicationUser("cliente1", DISCORD_ID, "mabgeek", ("cliente",))])
    profiles = InMemoryProfileRepository([
        Profile("cliente", "Cliente", ("panel.view",))])
    permissions = InMemoryPermissionRepository([
        Permission("panel.view", "Ver", ("dashboard.view",))])
    features = InMemoryFeatureRepository([
        Feature("dashboard.view", "Dashboard", category_id="geral",
                menu_id="inicio")])
    categories = InMemoryCategoryRepository([Category("geral", "Geral")])
    menus = InMemoryMenuRepository([
        Menu("inicio", "Início", "geral", feature_id="dashboard.view")])
    subfeatures = InMemorySubFeatureRepository([
        SubFeature("dashboard.view.resumo", "Resumo", "dashboard.view")])
    tokens = InMemoryAccessTokenRepository()
    service = AccessTokenService(
        tokens, users, companies, profiles, permissions, features,
        subfeatures=subfeatures, menus=menus, categories=categories)
    return service, tokens


def test_issue_stores_only_hash_and_expires_in_7_days():
    service, tokens = _service()
    token, plaintext = service.issue(user_id="cliente1", now=NOW)
    assert token.expires_at == "2026-12-22T12:00:00Z"
    stored = tokens.get(token.id)
    assert stored.token_hash == hash_access_token(plaintext)
    assert plaintext not in json.dumps(stored.to_dict())
    assert "token_hash" not in token.public_dict()


def test_authenticate_rolls_expiry_and_returns_access_tree():
    service, tokens = _service()
    token, plaintext = service.issue(user_id="cliente1", now=NOW)
    later = NOW + timedelta(days=6)
    access = service.authenticate(
        plaintext, discord_user_id=DISCORD_ID, now=later)
    assert access["company"]["id"] == "mabgeek"
    assert [f["id"] for f in access["features"]] == ["dashboard.view"]
    assert [s["id"] for s in access["subfeatures"]] == [
        "dashboard.view.resumo"]
    assert [m["id"] for m in access["menus"]] == ["inicio"]
    assert [c["id"] for c in access["categories"]] == ["geral"]
    # Rolante: validade empurrada para 7 dias após o uso.
    assert tokens.get(token.id).expires_at == "2026-12-28T12:00:00Z"


def test_expired_revoked_or_other_discord_user_loses_access():
    service, _ = _service()
    _, plaintext = service.issue(user_id="cliente1", now=NOW)
    with pytest.raises(AccessTokenError):
        service.authenticate(plaintext, discord_user_id="999999999999999999",
                             now=NOW)
    with pytest.raises(AccessTokenError):
        service.authenticate(plaintext, discord_user_id=DISCORD_ID,
                             now=NOW + timedelta(days=7))
    token, plaintext2 = service.issue(user_id="cliente1", now=NOW)
    service.revoke(token.id, now=NOW)
    with pytest.raises(AccessTokenError):
        service.authenticate(plaintext2, discord_user_id=DISCORD_ID, now=NOW)


def test_admin_api_crud_issue_and_revoke(tmp_path):
    app, _ = make_app(tmp_path, admin_ids=frozenset())
    app._panel.create_admin_user("dohko", "senha-forte-123",
                                 created_by="teste", profile="admin")
    login = app.handle("POST", "/api/admin/login", body=json.dumps(
        {"username": "dohko", "password": "senha-forte-123"}).encode())
    cookie = login.set_cookies[0].split(";")[0]
    headers = {"Cookie": cookie,
               "X-CSRF-Token": json.loads(login.body)["csrf_token"]}

    def call(method, path, payload=None):
        return app.handle(method, path, headers,
                          json.dumps(payload).encode()
                          if payload is not None else b"")

    assert call("POST", "/api/admin/companies",
                {"id": "mabgeek", "name": "MabGeek"}).status == 201
    assert call("POST", "/api/admin/categories",
                {"id": "geral", "name": "Geral",
                 "company_id": "mabgeek"}).status == 201
    assert call("POST", "/api/admin/menus",
                {"id": "inicio", "name": "Início", "category_id": "geral",
                 "feature_id": "dashboard.view"}).status == 201
    assert call("POST", "/api/admin/subfeatures",
                {"id": "dashboard.view.resumo", "name": "Resumo",
                 "feature_id": "dashboard.view"}).status == 201
    assert call("POST", "/api/admin/application-users",
                {"id": "cliente1", "discord_user_id": DISCORD_ID,
                 "company_id": "mabgeek",
                 "profile_ids": ["viewer"]}).status == 201
    # Empresa em uso não pode ser excluída.
    assert call("DELETE", "/api/admin/companies/mabgeek").status == 400

    issued = call("POST", "/api/admin/access-tokens",
                  {"user_id": "cliente1"})
    assert issued.status == 201
    data = json.loads(issued.body)
    assert data["access_token"].startswith("sophia_")
    assert "token_hash" not in data["token"]
    listed = json.loads(call("GET", "/api/admin/access-tokens").body)
    assert data["access_token"] not in json.dumps(listed)
    assert call("DELETE",
                f"/api/admin/access-tokens/{data['token']['id']}").status == 200
