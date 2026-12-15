"""Testes dos cadastros/RBAC: entidades, hash de senha e repositories.

Sem banco real: MongoDB com coleção falsa, JSON em arquivo temporário e
relacional com SQLite temporário, como em tests/test_storage.py.
"""

import copy

import pytest

from mabgeek_discord.bot.admin_users import AdminUser, hash_password, verify_password
from mabgeek_discord.bot.audit import AuditEvent
from mabgeek_discord.bot.registry import (
    AuthorizationService,
    EmbedTemplate,
    InMemoryFeatureRepository,
    InMemoryPermissionRepository,
    InMemoryProfileRepository,
    InMemoryTeamMemberRepository,
    JsonTeamMemberRepository,
    MongoTeamMemberRepository,
    ScheduledMessage,
    TeamMember,
    TeamRole,
    seed_rbac,
    team_member_by_discord,
)
from mabgeek_discord.bot.storage import StorageConfig, create_repositories

PASSWORD = "senha-forte-de-teste"


class FakeCollection:
    """Coleção Mongo falsa: interface mínima usada pelos repositories."""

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


class FakeMongoDatabase:
    def __init__(self):
        self.collections = {}

    def __getitem__(self, name):
        return self.collections.setdefault(name, FakeCollection())


def _seeded():
    features = InMemoryFeatureRepository()
    permissions = InMemoryPermissionRepository()
    profiles = InMemoryProfileRepository()
    counts = seed_rbac(features, permissions, profiles)
    return features, permissions, profiles, counts


def test_admin_password_is_only_stored_as_hash():
    password_hash = hash_password(PASSWORD)
    assert password_hash.startswith("pbkdf2_sha256$")
    assert PASSWORD not in password_hash
    assert verify_password(PASSWORD, password_hash)
    assert not verify_password("outra-senha-qualquer", password_hash)
    user = AdminUser(
        username="admin.exemplo", password_hash=password_hash, profile="admin"
    )
    assert "password_hash" not in user.public_dict()


def test_rbac_user_profiles_permissions_features():
    features, permissions, profiles, counts = _seeded()
    assert counts == {"features": 14, "permissions": 6, "profiles": 6}
    # Seed é idempotente (upsert por código).
    seed_rbac(features, permissions, profiles)
    assert len(profiles.list_all()) == 6

    # Usuário de administração existente (bot/admin_users.py): perfil único.
    admin = AdminUser(
        username="admin.exemplo",
        password_hash=hash_password(PASSWORD),
        profile="admin",
    )
    viewer = AdminUser(
        username="viewer.exemplo",
        password_hash=hash_password(PASSWORD),
        profile="viewer",
    )
    authz = AuthorizationService(profiles, permissions, features)
    assert authz.can(admin, "team.manage")
    assert authz.can(admin, "embeds.schedule")
    assert authz.can(admin, "events.view")
    assert authz.can(viewer, "dashboard.view")
    assert not authz.can(viewer, "guild_config.edit")
    assert not authz.can(viewer, "admin_users.manage")


def test_team_member_validation_and_discord_lookup():
    members = InMemoryTeamMemberRepository()
    member = TeamMember(
        id="tm-exemplo-0001",
        name="Pessoa Exemplo",
        role=TeamRole.TECH_LEADER,
        work_email="pessoa.exemplo@mabgeek.example",
        discord_user_id="123456789012345690",
        github_login="pessoa-exemplo",
    )
    members.save(member)
    found = team_member_by_discord(members, "123456789012345690")
    assert found is not None and found.role is TeamRole.TECH_LEADER
    with pytest.raises(ValueError):
        TeamMember(id="tm-x", name="X", work_email="não-é-email")
    with pytest.raises(ValueError):
        TeamMember(id="tm-x", name="X", discord_user_id="abc")


def test_mongo_repositories_round_trip_with_dates():
    database = FakeMongoDatabase()
    members = MongoTeamMemberRepository(database["team_members"])
    members.save(TeamMember(id="tm-1", name="Pessoa Exemplo"))
    doc = database["team_members"].docs["tm-1"]
    assert doc["_id"] == "tm-1"
    # Data vira datetime no Mongo (TTL/índices), volta ISO na entidade.
    assert not isinstance(doc["created_at"], str)
    assert members.get("tm-1").name == "Pessoa Exemplo"



def test_json_and_sql_backends_via_factory(tmp_path):
    json_repos = create_repositories(
        StorageConfig(
            backend="json", registry_file=str(tmp_path / "registry.json")
        )
    )
    json_repos.team_members.save(TeamMember(id="tm-1", name="Pessoa Exemplo"))
    assert JsonTeamMemberRepository(
        tmp_path / "registry.json"
    ).get("tm-1").name == "Pessoa Exemplo"

    sql_repos = create_repositories(
        StorageConfig(
            backend="sql",
            database_url=f"sqlite:///{tmp_path / 'sophia.db'}",
        )
    )
    seed_rbac(sql_repos.features, sql_repos.permissions, sql_repos.profiles)
    user = AdminUser(
        username="admin.exemplo",
        password_hash=hash_password(PASSWORD),
        profile="admin",
    )
    sql_repos.admin_users.save(user)
    assert sql_repos.admin_users.get("admin.exemplo").profile == "admin"
    authz = AuthorizationService(
        sql_repos.profiles, sql_repos.permissions, sql_repos.features
    )
    assert authz.can(user, "events.view")


def test_mongodb_backend_via_factory_wires_registry():
    database = FakeMongoDatabase()
    repos = create_repositories(
        StorageConfig(backend="mongodb", mongodb_uri="mongodb://fake"),
        mongo_database=database,
    )
    seed_rbac(repos.features, repos.permissions, repos.profiles)
    assert len(database["features"].docs) == 14
    repos.audit_events.append(
        AuditEvent(id="evt-1", action="config_update", guild_id=123456789012345678)
    )
    assert repos.audit_events.list_recent()[0].action == "config_update"
    repos.embed_templates.save(
        EmbedTemplate(id="tpl-1", name="Anúncio", payload={"embeds": []})
    )
    repos.scheduled_messages.save(
        ScheduledMessage(
            id="sched-1", name="Live", run_at="2026-12-19T22:00:00Z",
            payload={"embeds": []}, recurrence="weekly",
        )
    )
    assert repos.scheduled_messages.get("sched-1").recurrence == "weekly"
