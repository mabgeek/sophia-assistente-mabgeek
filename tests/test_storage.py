"""Testes da persistência: Mongo com fake, relacional com SQLite, sem banco real."""

import copy
import json

import pytest

from mabgeek_discord.bot.guilds import GuildConfig
from mabgeek_discord.bot.reaction_roles import (
    EmojiRef,
    ReactionRolePair,
    ReactionRolePanel,
)
from mabgeek_discord.bot.roles import RoleBinding
from mabgeek_discord.bot.storage import (
    MongoGuildConfigRepository,
    MongoReactionRoleRepository,
    MongoRoleBindingRepository,
    SqlGuildConfigRepository,
    SqlReactionRoleRepository,
    SqlRoleBindingRepository,
    StorageConfig,
    StorageConfigError,
    _sql_store,
    create_repositories,
)

GUILD = 111111111111111111


class FakeCollection:
    """Coleção Mongo falsa: mesma interface mínima do pymongo usada aqui."""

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


def sample_config():
    return GuildConfig(
        guild_id=GUILD, guild_name="MAB GEEK",
        welcome_enabled=True, welcome_channel_id=222,
    )


def sample_panel():
    return ReactionRolePanel(
        id="painel-1", guild_id=GUILD, channel_id=333, message_id=444,
        pairs=(ReactionRolePair(EmojiRef(name="🎮"), 555, "Gamer"),),
    )


def sample_binding():
    return RoleBinding("sophia:role:gamer", 555, "Gamer", guild_id=GUILD)


def exercise_repositories(repositories):
    """CRUD completo dos três repositories, igual em qualquer backend."""
    config, panel, binding = sample_config(), sample_panel(), sample_binding()
    assert repositories.guild_configs.get(GUILD) is None
    repositories.guild_configs.save(config)
    assert repositories.guild_configs.get(GUILD) == config
    assert repositories.guild_configs.list_all() == [config]

    repositories.reaction_roles.save(panel)
    assert repositories.reaction_roles.get("painel-1") == panel
    assert repositories.reaction_roles.list_for_guild(GUILD) == [panel]
    assert repositories.reaction_roles.find_by_message(GUILD, 333, 444) == panel
    assert repositories.reaction_roles.delete("painel-1") is True
    assert repositories.reaction_roles.get("painel-1") is None

    repositories.button_roles.save(binding)
    assert repositories.button_roles.get("sophia:role:gamer") == binding
    assert repositories.button_roles.list_all() == [binding]
    assert repositories.button_roles.delete("sophia:role:gamer") is True
    assert repositories.button_roles.list_all() == []


def test_mongo_repositories_with_fake():
    database = FakeMongoDatabase()
    repositories = create_repositories(
        StorageConfig(backend="mongodb", mongodb_uri="mongodb://fake"),
        mongo_database=database,
    )
    assert repositories.backend == "mongodb"
    assert isinstance(repositories.guild_configs, MongoGuildConfigRepository)
    assert isinstance(repositories.reaction_roles, MongoReactionRoleRepository)
    assert isinstance(repositories.button_roles, MongoRoleBindingRepository)
    exercise_repositories(repositories)
    # Documento guardado com _id = chave do agregado.
    assert database["guild_configs"].docs[GUILD]["guild_name"] == "MAB GEEK"


def test_sql_repositories_with_sqlite(tmp_path):
    url = f"sqlite:///{tmp_path}/sophia.db"
    repositories = create_repositories(
        StorageConfig(backend="sql", database_url=url)
    )
    assert isinstance(repositories.guild_configs, SqlGuildConfigRepository)
    assert isinstance(repositories.reaction_roles, SqlReactionRoleRepository)
    assert isinstance(repositories.button_roles, SqlRoleBindingRepository)
    exercise_repositories(repositories)
    # Outra conexão no mesmo arquivo enxerga (painel ↔ bot).
    other = create_repositories(StorageConfig(backend="sql", database_url=url))
    assert other.guild_configs.get(GUILD) == sample_config()
    # Upsert: salvar de novo atualiza, não duplica.
    repositories.guild_configs.save(
        GuildConfig(guild_id=GUILD, guild_name="Novo nome")
    )
    assert len(repositories.guild_configs.list_all()) == 1
    assert repositories.guild_configs.get(GUILD).guild_name == "Novo nome"


def test_hybrid_splits_documents_and_bindings(tmp_path):
    database = FakeMongoDatabase()
    repositories = create_repositories(
        StorageConfig(
            backend="hybrid",
            mongodb_uri="mongodb://fake",
            database_url=f"sqlite:///{tmp_path}/sophia.db",
        ),
        mongo_database=database,
    )
    assert isinstance(repositories.guild_configs, MongoGuildConfigRepository)
    assert isinstance(repositories.reaction_roles, MongoReactionRoleRepository)
    assert isinstance(repositories.button_roles, SqlRoleBindingRepository)
    exercise_repositories(repositories)


def test_json_is_default_fallback(tmp_path):
    config = StorageConfig.from_env(
        {},
        guild_configs_file=str(tmp_path / "guild_configs.json"),
        reaction_roles_file=str(tmp_path / "reaction_roles.json"),
        button_roles_file=str(tmp_path / "button_roles.json"),
    )
    assert config.backend == "json"
    exercise_repositories(create_repositories(config))
    assert (tmp_path / "guild_configs.json").exists()


def test_backend_selection_from_env():
    assert StorageConfig.from_env({}).backend == "json"
    assert StorageConfig.from_env(
        {"SOPHIA_MONGODB_URI": "mongodb://x"}
    ).backend == "mongodb"
    assert StorageConfig.from_env(
        {"SOPHIA_DATABASE_URL": "sqlite:///x.db"}
    ).backend == "sql"
    assert StorageConfig.from_env({
        "SOPHIA_MONGODB_URI": "mongodb://x",
        "SOPHIA_DATABASE_URL": "sqlite:///x.db",
    }).backend == "hybrid"
    with pytest.raises(StorageConfigError):
        StorageConfig.from_env({"SOPHIA_STORAGE_BACKEND": "oracle"})
    with pytest.raises(StorageConfigError):
        StorageConfig.from_env({"SOPHIA_STORAGE_BACKEND": "mongodb"})
    with pytest.raises(StorageConfigError):
        StorageConfig.from_env({"SOPHIA_STORAGE_BACKEND": "hybrid",
                                "SOPHIA_MONGODB_URI": "mongodb://x"})


def test_uris_never_leak_in_summary():
    config = StorageConfig.from_env({
        "SOPHIA_MONGODB_URI": "mongodb://usuario:senha-secreta@host/db",
        "SOPHIA_DATABASE_URL": "postgresql://usuario:outra-senha@host/db",
    })
    summary = json.dumps(config.safe_summary())
    assert "senha-secreta" not in summary and "outra-senha" not in summary
    assert config.safe_summary()["storage_backend"] == "hybrid"


def test_sql_store_rejects_unknown_scheme():
    with pytest.raises(StorageConfigError):
        _sql_store("mysql://host/db")
