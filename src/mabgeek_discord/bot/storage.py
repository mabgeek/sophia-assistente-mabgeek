"""Camada de persistência (Ports & Adapters): JSON, MongoDB e relacional.

Os services só conhecem as portas (``GuildConfigRepository``,
``ReactionRoleRepository``, ``RoleBindingRepository``). Aqui ficam os
adaptadores de banco e a fábrica que escolhe o backend **só por variáveis
de ambiente** — nenhum segredo no código:

- ``SOPHIA_STORAGE_BACKEND``: ``json`` (padrão/fallback local da VM),
  ``mongodb``, ``sql`` ou ``hybrid``. Sem a variável, a presença das URIs
  decide: as duas → ``hybrid``; só uma → aquele banco; nenhuma → ``json``.
- ``SOPHIA_MONGODB_URI`` / ``SOPHIA_MONGODB_DATABASE`` (padrão ``sophia``).
- ``SOPHIA_DATABASE_URL``: ``sqlite:///caminho.db`` (stdlib) ou
  ``postgresql://...`` (driver opcional ``psycopg``).

Qual dado vai para qual banco (modo ``hybrid``, o recomendado em produção):
configuração por servidor e painéis de cargos por reação são documentos
aninhados → **MongoDB** (coleções ``guild_configs`` e
``reaction_role_panels``); atribuições de botões de cargo são tabulares e
consultáveis → **relacional** (tabela ``button_role_bindings``). Nos modos
``mongodb``/``sql`` tudo vai para um banco só. Ver ``docs/database.md``.

Drivers são dependências opcionais (``pip install ".[mongo]"`` /
``".[postgres]"``) e importados preguiçosamente: sem banco configurado, a
Sophia roda só com a stdlib + JSON, como hoje na VM.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import unquote, urlparse

from .guilds import (
    GuildConfig,
    GuildConfigRepository,
    JsonFileGuildConfigRepository,
)
from .reaction_roles import (
    JsonFileReactionRoleRepository,
    ReactionRolePanel,
    ReactionRoleRepository,
)
from .admin_users import (
    AdminUser,
    AdminUserRepository,
    JsonFileAdminUserRepository,
)
from .audit import (
    AuditEvent,
    AuditEventRepository,
    JsonFileAuditEventRepository,
    _filter_recent,
)
from .registry import (
    JsonDiscordUserRepository,
    JsonEmbedTemplateRepository,
    JsonFeatureRepository,
    JsonPanelSessionRepository,
    JsonPanelStateRepository,
    JsonPermissionRepository,
    JsonProfileRepository,
    JsonScheduledMessageRepository,
    JsonTeamMemberRepository,
    MongoDiscordUserRepository,
    MongoEmbedTemplateRepository,
    MongoFeatureRepository,
    MongoPanelSessionRepository,
    MongoPanelStateRepository,
    MongoPermissionRepository,
    MongoProfileRepository,
    MongoScheduledMessageRepository,
    MongoTeamMemberRepository,
    SqlDiscordUserRepository,
    SqlEmbedTemplateRepository,
    SqlFeatureRepository,
    SqlPanelSessionRepository,
    SqlPanelStateRepository,
    SqlPermissionRepository,
    SqlProfileRepository,
    SqlScheduledMessageRepository,
    SqlTeamMemberRepository,
)
from .guild_modules import (
    JsonAnnouncementRepository,
    JsonGuildModuleConfigRepository,
    JsonModerationCaseRepository,
    JsonSupportTicketRepository,
    MongoAnnouncementRepository,
    MongoGuildModuleConfigRepository,
    MongoModerationCaseRepository,
    MongoSupportTicketRepository,
    SqlAnnouncementRepository,
    SqlGuildModuleConfigRepository,
    SqlModerationCaseRepository,
    SqlSupportTicketRepository,
)
from .roles import (
    JsonFileRoleBindingRepository,
    RoleBinding,
    RoleBindingRepository,
    create_repository,
)

BACKENDS = ("json", "mongodb", "sql", "hybrid")


class StorageConfigError(ValueError):
    """Backend/URI de banco inválido ou driver opcional ausente."""


@dataclass(frozen=True)
class StorageConfig:
    """Escolha de backend + URIs (só do ambiente; URIs nunca são logadas)."""

    backend: str = "json"
    mongodb_uri: str = ""
    mongodb_database: str = "sophia"
    database_url: str = ""
    guild_configs_file: str = "guild_configs.json"
    reaction_roles_file: str = "reaction_roles.json"
    button_roles_file: str = "button_roles.json"
    audit_events_file: str = "audit_events.json"
    admin_users_file: str = "admin_users.json"
    registry_file: str = "registry.json"
    button_role_bindings: str = ""

    @classmethod
    def from_env(
        cls, environ: Mapping[str, str] | None = None, **file_defaults: str
    ) -> StorageConfig:
        env: Mapping[str, str] = os.environ if environ is None else environ
        mongodb_uri = env.get("SOPHIA_MONGODB_URI", "").strip()
        database_url = env.get("SOPHIA_DATABASE_URL", "").strip()
        backend = env.get("SOPHIA_STORAGE_BACKEND", "").strip().lower()
        if not backend:
            if mongodb_uri and database_url:
                backend = "hybrid"
            elif mongodb_uri:
                backend = "mongodb"
            elif database_url:
                backend = "sql"
            else:
                backend = "json"
        if backend not in BACKENDS:
            raise StorageConfigError(
                f"SOPHIA_STORAGE_BACKEND inválido: {backend!r} "
                f"(use {'/'.join(BACKENDS)})"
            )
        if backend in ("mongodb", "hybrid") and not mongodb_uri:
            raise StorageConfigError(
                "SOPHIA_MONGODB_URI é obrigatória para o backend "
                f"{backend} (defina só no ambiente, nunca no código)."
            )
        if backend in ("sql", "hybrid") and not database_url:
            raise StorageConfigError(
                "SOPHIA_DATABASE_URL é obrigatória para o backend "
                f"{backend} (ex.: sqlite:///sophia.db ou postgresql://...)."
            )
        return cls(
            backend=backend,
            mongodb_uri=mongodb_uri,
            mongodb_database=env.get("SOPHIA_MONGODB_DATABASE", "sophia").strip()
            or "sophia",
            database_url=database_url,
            guild_configs_file=file_defaults.get(
                "guild_configs_file", "guild_configs.json"
            ),
            reaction_roles_file=file_defaults.get(
                "reaction_roles_file", "reaction_roles.json"
            ),
            button_roles_file=file_defaults.get(
                "button_roles_file", "button_roles.json"
            ),
            audit_events_file=file_defaults.get(
                "audit_events_file", "audit_events.json"
            ),
            admin_users_file=file_defaults.get(
                "admin_users_file", "admin_users.json"
            ),
            registry_file=env.get("SOPHIA_REGISTRY_FILE", "").strip()
            or file_defaults.get("registry_file", "registry.json"),
            button_role_bindings=file_defaults.get("button_role_bindings", ""),
        )

    def safe_summary(self) -> dict[str, object]:
        """Resumo sem URIs (podem conter senha): só backend e presença."""
        return {
            "storage_backend": self.backend,
            "mongodb_configured": bool(self.mongodb_uri),
            "database_configured": bool(self.database_url),
        }


@dataclass(frozen=True)
class Repositories:
    """Os três repositories já ligados ao backend escolhido."""

    guild_configs: GuildConfigRepository
    reaction_roles: ReactionRoleRepository
    button_roles: RoleBindingRepository
    backend: str
    audit_events: AuditEventRepository | None = None
    admin_users: AdminUserRepository | None = None
    # Cadastros/RBAC de bot/registry.py (docs/data-model.md).
    team_members: Any = None
    profiles: Any = None
    permissions: Any = None
    features: Any = None
    users: Any = None
    panel_sessions: Any = None
    panel_states: Any = None
    embed_templates: Any = None
    scheduled_messages: Any = None
    # Módulos por servidor (bot/guild_modules.py): moderação/suporte/
    # conteúdo/voz — config, tickets, anúncios e casos de moderação.
    module_configs: Any = None
    support_tickets: Any = None
    announcements: Any = None
    moderation_cases: Any = None


# --- MongoDB -----------------------------------------------------------------
# Coleções injetáveis: em produção vêm do pymongo; nos testes, fakes com a
# mesma interface mínima (find_one/find/replace_one/delete_one).


class _MongoCollectionRepo:
    def __init__(self, collection: Any) -> None:
        self._collection = collection
        self._lock = threading.Lock()

    def _get_doc(self, key: Any) -> dict[str, Any] | None:
        with self._lock:
            return self._collection.find_one({"_id": key})

    def _save_doc(self, key: Any, doc: dict[str, Any]) -> None:
        with self._lock:
            self._collection.replace_one({"_id": key}, {"_id": key, **doc}, upsert=True)

    def _delete_doc(self, key: Any) -> bool:
        with self._lock:
            result = self._collection.delete_one({"_id": key})
            return bool(getattr(result, "deleted_count", 0))

    def _all_docs(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._collection.find({}))


class MongoGuildConfigRepository(_MongoCollectionRepo):
    """GuildConfig como documento ``{_id: guild_id, ...config}``."""

    def get(self, guild_id: int) -> GuildConfig | None:
        doc = self._get_doc(guild_id)
        return GuildConfig.from_dict(doc) if doc else None

    def save(self, config: GuildConfig) -> None:
        self._save_doc(config.guild_id, config.to_dict())

    def list_all(self) -> list[GuildConfig]:
        configs = [GuildConfig.from_dict(doc) for doc in self._all_docs()]
        return sorted(configs, key=lambda c: c.guild_id)


class MongoReactionRoleRepository(_MongoCollectionRepo):
    """Painel como documento ``{_id: panel_id, ...panel}``."""

    def get(self, panel_id: str) -> ReactionRolePanel | None:
        doc = self._get_doc(panel_id)
        return ReactionRolePanel.from_dict(doc) if doc else None

    def save(self, panel: ReactionRolePanel) -> None:
        self._save_doc(panel.id, panel.to_dict())

    def delete(self, panel_id: str) -> bool:
        return self._delete_doc(panel_id)

    def list_all(self) -> list[ReactionRolePanel]:
        panels = [ReactionRolePanel.from_dict(doc) for doc in self._all_docs()]
        return sorted(panels, key=lambda p: p.id)

    def list_for_guild(self, guild_id: int) -> list[ReactionRolePanel]:
        return [p for p in self.list_all() if p.guild_id == guild_id]

    def find_by_message(self, guild_id, channel_id, message_id):
        for panel in self.list_all():
            if (panel.guild_id, panel.channel_id, panel.message_id) == (
                guild_id, channel_id, message_id
            ):
                return panel
        return None


class MongoRoleBindingRepository(_MongoCollectionRepo):
    """Atribuição como documento ``{_id: custom_id, ...binding}``."""

    def get(self, custom_id: str) -> RoleBinding | None:
        doc = self._get_doc(custom_id)
        return _binding_from_dict(doc) if doc else None

    def save(self, binding: RoleBinding) -> None:
        self._save_doc(binding.custom_id, asdict(binding))

    def delete(self, custom_id: str) -> bool:
        return self._delete_doc(custom_id)

    def list_all(self) -> list[RoleBinding]:
        bindings = [_binding_from_dict(doc) for doc in self._all_docs()]
        return sorted(bindings, key=lambda b: b.custom_id)


class MongoAuditEventRepository(_MongoCollectionRepo):
    """Evento de auditoria como documento ``{_id: event_id, ...event}``."""

    def append(self, event: AuditEvent) -> None:
        self._save_doc(event.id, event.to_dict())

    def list_recent(self, *, limit=100, action=None, guild_id=None):
        events = [AuditEvent.from_dict(doc) for doc in self._all_docs()]
        return _filter_recent(events, limit=limit, action=action, guild_id=guild_id)

    def count(self) -> int:
        return len(self._all_docs())


class MongoAdminUserRepository(_MongoCollectionRepo):
    """Conta admin como documento ``{_id: username, ...user}`` (só hash)."""

    def get(self, username):
        doc = self._get_doc(username)
        return AdminUser.from_dict(doc) if doc else None

    def save(self, user):
        self._save_doc(user.username, user.to_dict())

    def delete(self, username):
        return self._delete_doc(username)

    def list_all(self):
        users = [AdminUser.from_dict(doc) for doc in self._all_docs()]
        return sorted(users, key=lambda u: u.username)


def _binding_from_dict(data: Mapping[str, Any]) -> RoleBinding:
    return RoleBinding(
        custom_id=str(data["custom_id"]),
        role_id=int(data["role_id"]),
        label=str(data.get("label", "")),
        guild_id=int(data["guild_id"]) if data.get("guild_id") else None,
    )


def _mongo_database(config: StorageConfig):  # -> pymongo Database
    try:
        from pymongo import MongoClient
    except ImportError as exc:
        raise StorageConfigError(
            'Driver do MongoDB ausente: instale com pip install ".[mongo]".'
        ) from exc
    return MongoClient(config.mongodb_uri)[config.mongodb_database]


# --- Relacional (SQLite stdlib / PostgreSQL via psycopg opcional) ------------
# Uma tabela por agregado: chave + guild_id indexável + payload JSON. Mantém
# o domínio como fonte da verdade e migra fácil entre SQLite e PostgreSQL.


class _SqlStore:
    def __init__(self, connection: Any, placeholder: str) -> None:
        self._conn = connection
        self._ph = placeholder
        self._lock = threading.Lock()
        with self._lock:
            for table, key_type in (
                ("guild_configs", "BIGINT"),
                ("reaction_role_panels", "TEXT"),
                ("button_role_bindings", "TEXT"),
                ("audit_events", "TEXT"),
                ("admin_users", "TEXT"),
                ("team_members", "TEXT"),
                ("profiles", "TEXT"),
                ("permissions", "TEXT"),
                ("features", "TEXT"),
                ("users", "TEXT"),
                ("panel_sessions", "TEXT"),
                ("panel_states", "TEXT"),
                ("embed_templates", "TEXT"),
                ("scheduled_messages", "TEXT"),
                ("guild_module_configs", "TEXT"),
                ("support_tickets", "TEXT"),
                ("announcements", "TEXT"),
                ("moderation_cases", "TEXT"),
            ):
                self._execute(
                    f"CREATE TABLE IF NOT EXISTS {table} ("
                    f"id {key_type} PRIMARY KEY, guild_id BIGINT, payload TEXT NOT NULL)"
                )
            self._conn.commit()

    def _execute(self, sql: str, params: tuple = ()):
        cursor = self._conn.cursor()
        cursor.execute(sql, params)
        return cursor

    def get(self, table: str, key: Any) -> dict[str, Any] | None:
        with self._lock:
            row = self._execute(
                f"SELECT payload FROM {table} WHERE id = {self._ph}", (key,)
            ).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, table: str, key: Any, guild_id: int | None, doc: dict) -> None:
        ph = self._ph
        with self._lock:
            self._execute(
                f"INSERT INTO {table} (id, guild_id, payload) VALUES ({ph}, {ph}, {ph}) "
                f"ON CONFLICT (id) DO UPDATE SET guild_id = excluded.guild_id, "
                f"payload = excluded.payload",
                (key, guild_id, json.dumps(doc, ensure_ascii=False)),
            )
            self._conn.commit()

    def delete(self, table: str, key: Any) -> bool:
        with self._lock:
            cursor = self._execute(
                f"DELETE FROM {table} WHERE id = {self._ph}", (key,)
            )
            self._conn.commit()
            return bool(cursor.rowcount)

    def list_all(self, table: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._execute(f"SELECT payload FROM {table}").fetchall()
        return [json.loads(row[0]) for row in rows]


class SqlGuildConfigRepository:
    def __init__(self, store: _SqlStore) -> None:
        self._store = store

    def get(self, guild_id: int) -> GuildConfig | None:
        doc = self._store.get("guild_configs", guild_id)
        return GuildConfig.from_dict(doc) if doc else None

    def save(self, config: GuildConfig) -> None:
        self._store.save(
            "guild_configs", config.guild_id, config.guild_id, config.to_dict()
        )

    def list_all(self) -> list[GuildConfig]:
        configs = [
            GuildConfig.from_dict(doc)
            for doc in self._store.list_all("guild_configs")
        ]
        return sorted(configs, key=lambda c: c.guild_id)


class SqlReactionRoleRepository:
    def __init__(self, store: _SqlStore) -> None:
        self._store = store

    def get(self, panel_id: str) -> ReactionRolePanel | None:
        doc = self._store.get("reaction_role_panels", panel_id)
        return ReactionRolePanel.from_dict(doc) if doc else None

    def save(self, panel: ReactionRolePanel) -> None:
        self._store.save(
            "reaction_role_panels", panel.id, panel.guild_id, panel.to_dict()
        )

    def delete(self, panel_id: str) -> bool:
        return self._store.delete("reaction_role_panels", panel_id)

    def list_all(self) -> list[ReactionRolePanel]:
        panels = [
            ReactionRolePanel.from_dict(doc)
            for doc in self._store.list_all("reaction_role_panels")
        ]
        return sorted(panels, key=lambda p: p.id)

    def list_for_guild(self, guild_id: int) -> list[ReactionRolePanel]:
        return [p for p in self.list_all() if p.guild_id == guild_id]

    def find_by_message(self, guild_id, channel_id, message_id):
        for panel in self.list_all():
            if (panel.guild_id, panel.channel_id, panel.message_id) == (
                guild_id, channel_id, message_id
            ):
                return panel
        return None


class SqlRoleBindingRepository:
    def __init__(self, store: _SqlStore) -> None:
        self._store = store

    def get(self, custom_id: str) -> RoleBinding | None:
        doc = self._store.get("button_role_bindings", custom_id)
        return _binding_from_dict(doc) if doc else None

    def save(self, binding: RoleBinding) -> None:
        self._store.save(
            "button_role_bindings",
            binding.custom_id,
            binding.guild_id,
            asdict(binding),
        )

    def delete(self, custom_id: str) -> bool:
        return self._store.delete("button_role_bindings", custom_id)

    def list_all(self) -> list[RoleBinding]:
        bindings = [
            _binding_from_dict(doc)
            for doc in self._store.list_all("button_role_bindings")
        ]
        return sorted(bindings, key=lambda b: b.custom_id)


class SqlAuditEventRepository:
    """Auditoria tabular (quem/quando/ação consultáveis no relacional)."""

    def __init__(self, store: _SqlStore) -> None:
        self._store = store

    def append(self, event: AuditEvent) -> None:
        self._store.save("audit_events", event.id, event.guild_id, event.to_dict())

    def list_recent(self, *, limit=100, action=None, guild_id=None):
        events = [
            AuditEvent.from_dict(doc) for doc in self._store.list_all("audit_events")
        ]
        return _filter_recent(events, limit=limit, action=action, guild_id=guild_id)

    def count(self) -> int:
        return len(self._store.list_all("audit_events"))


class SqlAdminUserRepository:
    """Contas admin no relacional (só hash de senha, nunca texto puro)."""

    def __init__(self, store: _SqlStore) -> None:
        self._store = store

    def get(self, username):
        doc = self._store.get("admin_users", username)
        return AdminUser.from_dict(doc) if doc else None

    def save(self, user):
        self._store.save("admin_users", user.username, None, user.to_dict())

    def delete(self, username):
        return self._store.delete("admin_users", username)

    def list_all(self):
        users = [AdminUser.from_dict(d) for d in self._store.list_all("admin_users")]
        return sorted(users, key=lambda u: u.username)


def _sql_store(database_url: str) -> _SqlStore:
    parsed = urlparse(database_url)
    scheme = parsed.scheme.lower()
    if scheme in ("sqlite", "sqlite3"):
        # sqlite:///relativo.db | sqlite:////absoluto.db | sqlite:///:memory:
        path = unquote(parsed.path)
        if path.startswith("/") and not database_url.startswith("sqlite:////"):
            path = path[1:]
        connection = sqlite3.connect(path or ":memory:", check_same_thread=False)
        return _SqlStore(connection, "?")
    if scheme in ("postgres", "postgresql"):
        try:
            import psycopg
        except ImportError as exc:
            raise StorageConfigError(
                'Driver do PostgreSQL ausente: instale com pip install ".[postgres]".'
            ) from exc
        return _SqlStore(psycopg.connect(database_url), "%s")
    raise StorageConfigError(
        "SOPHIA_DATABASE_URL deve começar com sqlite:/// ou postgresql:// "
        f"(recebido esquema {scheme!r})."
    )


# --- Fábrica -------------------------------------------------------------------


def create_repositories(
    config: StorageConfig,
    *,
    mongo_database: Any = None,
    sql_store: _SqlStore | None = None,
) -> Repositories:
    """Monta os repositories do backend escolhido (JSON = fallback local).

    ``mongo_database``/``sql_store`` injetáveis para testes com fakes, sem
    exigir banco real.
    """
    backend = config.backend
    if backend == "json":
        return Repositories(
            guild_configs=JsonFileGuildConfigRepository(config.guild_configs_file),
            reaction_roles=JsonFileReactionRoleRepository(config.reaction_roles_file),
            button_roles=create_repository(
                config.button_roles_file, config.button_role_bindings
            ),
            backend=backend,
            audit_events=JsonFileAuditEventRepository(config.audit_events_file),
            admin_users=JsonFileAdminUserRepository(config.admin_users_file),
            **_json_registry(config.registry_file),
        )
    database = None
    if backend in ("mongodb", "hybrid"):
        database = mongo_database if mongo_database is not None else _mongo_database(config)
    store = None
    if backend in ("sql", "hybrid"):
        store = sql_store if sql_store is not None else _sql_store(config.database_url)
    if backend == "mongodb":
        return Repositories(
            guild_configs=MongoGuildConfigRepository(database["guild_configs"]),
            reaction_roles=MongoReactionRoleRepository(
                database["reaction_role_panels"]
            ),
            button_roles=MongoRoleBindingRepository(
                database["button_role_bindings"]
            ),
            backend=backend,
            audit_events=MongoAuditEventRepository(database["audit_events"]),
            admin_users=MongoAdminUserRepository(database["admin_users"]),
            **_mongo_registry(database),
        )
    if backend == "sql":
        assert store is not None
        return Repositories(
            guild_configs=SqlGuildConfigRepository(store),
            reaction_roles=SqlReactionRoleRepository(store),
            button_roles=SqlRoleBindingRepository(store),
            backend=backend,
            audit_events=SqlAuditEventRepository(store),
            admin_users=SqlAdminUserRepository(store),
            **_sql_registry(store),
        )
    # hybrid: documentos no MongoDB, botões tabulares no relacional.
    assert store is not None
    return Repositories(
        guild_configs=MongoGuildConfigRepository(database["guild_configs"]),
        reaction_roles=MongoReactionRoleRepository(database["reaction_role_panels"]),
        button_roles=SqlRoleBindingRepository(store),
        backend=backend,
        # Auditoria é tabular/consultável: vai para o relacional no hybrid.
        audit_events=SqlAuditEventRepository(store),
        admin_users=SqlAdminUserRepository(store),
        # Cadastros/RBAC são documentos: ficam no MongoDB.
        **_mongo_registry(database),
    )


def _json_registry(path: str) -> dict[str, Any]:
    return {
        "team_members": JsonTeamMemberRepository(path),
        "profiles": JsonProfileRepository(path),
        "permissions": JsonPermissionRepository(path),
        "features": JsonFeatureRepository(path),
        "users": JsonDiscordUserRepository(path),
        "panel_sessions": JsonPanelSessionRepository(path),
        "panel_states": JsonPanelStateRepository(path),
        "embed_templates": JsonEmbedTemplateRepository(path),
        "scheduled_messages": JsonScheduledMessageRepository(path),
        "module_configs": JsonGuildModuleConfigRepository(path),
        "support_tickets": JsonSupportTicketRepository(path),
        "announcements": JsonAnnouncementRepository(path),
        "moderation_cases": JsonModerationCaseRepository(path),
    }


def _mongo_registry(database: Any) -> dict[str, Any]:
    return {
        "team_members": MongoTeamMemberRepository(database["team_members"]),
        "profiles": MongoProfileRepository(database["profiles"]),
        "permissions": MongoPermissionRepository(database["permissions"]),
        "features": MongoFeatureRepository(database["features"]),
        "users": MongoDiscordUserRepository(database["users"]),
        "panel_sessions": MongoPanelSessionRepository(database["panel_sessions"]),
        "panel_states": MongoPanelStateRepository(database["panel_states"]),
        "embed_templates": MongoEmbedTemplateRepository(
            database["embed_templates"]
        ),
        "scheduled_messages": MongoScheduledMessageRepository(
            database["scheduled_messages"]
        ),
        "module_configs": MongoGuildModuleConfigRepository(
            database["guild_module_configs"]
        ),
        "support_tickets": MongoSupportTicketRepository(
            database["support_tickets"]
        ),
        "announcements": MongoAnnouncementRepository(database["announcements"]),
        "moderation_cases": MongoModerationCaseRepository(
            database["moderation_cases"]
        ),
    }


def _sql_registry(store: _SqlStore) -> dict[str, Any]:
    return {
        "team_members": SqlTeamMemberRepository(store),
        "profiles": SqlProfileRepository(store),
        "permissions": SqlPermissionRepository(store),
        "features": SqlFeatureRepository(store),
        "users": SqlDiscordUserRepository(store),
        "panel_sessions": SqlPanelSessionRepository(store),
        "panel_states": SqlPanelStateRepository(store),
        "embed_templates": SqlEmbedTemplateRepository(store),
        "scheduled_messages": SqlScheduledMessageRepository(store),
        "module_configs": SqlGuildModuleConfigRepository(store),
        "support_tickets": SqlSupportTicketRepository(store),
        "announcements": SqlAnnouncementRepository(store),
        "moderation_cases": SqlModerationCaseRepository(store),
    }
