"""Configuração por servidor (multi-guild): cada servidor, suas preferências.

Quando a Sophia entra num servidor novo (evento ``guild_create`` do Gateway,
``on_guild_join`` no discord.py), ela ganha uma :class:`GuildConfig` com
**padrões seguros**: comandos e menções ligados, nenhuma mensagem automática
de boas-vindas (nada de spam em servidor alheio) e button roles ligados só
onde houver botão configurado. Ao sair (``guild_delete``/``on_guild_remove``)
a configuração é marcada inativa — não apagada — para o servidor recuperar
as preferências se convidar a Sophia de volta.

Persistência via Repository (Ports & Adapters): JSON local por ora
(``guild_configs.json``, fora do Git), substituível por banco de dados sem
mexer no service. Nenhum segredo aqui: só IDs públicos e preferências.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Protocol

from .commands import validate_disabled_commands


def validate_prefix(prefix: str) -> str:
    """Mesma regra do prefixo global: 1–3 caracteres, sem espaço."""
    text = (prefix or "").strip()
    if not text or len(text) > 3 or any(ch.isspace() for ch in text):
        raise ValueError(f"prefixo inválido: {prefix!r} (1–3 caracteres, sem espaço)")
    return text


# Limites dos embeds de entrada/saída de membros (docs/member-events.md).
MAX_EVENT_TITLE = 256        # limite de título de embed do Discord
MAX_EVENT_DESCRIPTION = 2000
MAX_EVENT_IMAGE_URL = 2048
DEFAULT_WELCOME_TITLE = "Bem-vindo(a), {usuario}! 👋"
DEFAULT_WELCOME_DESCRIPTION = "{usuario} entrou no servidor **{servidor}**. Seja bem-vindo(a)!"
DEFAULT_FAREWELL_TITLE = "Até logo, {usuario} 👋"
DEFAULT_FAREWELL_DESCRIPTION = "{usuario} saiu do servidor **{servidor}**."
DEFAULT_WELCOME_COLOR = 0x2ECC71
DEFAULT_FAREWELL_COLOR = 0xE74C3C


def _validate_event_fields(
    *,
    channel_id: int | None,
    title: str,
    description: str,
    color: int,
    image_url: str,
    label: str,
) -> None:
    if channel_id is not None and (
        not isinstance(channel_id, int) or isinstance(channel_id, bool) or channel_id <= 0
    ):
        raise ValueError(f"{label}_channel_id deve ser inteiro positivo ou null")
    if len(title) > MAX_EVENT_TITLE:
        raise ValueError(f"{label}_title deve ter no máximo {MAX_EVENT_TITLE} caracteres")
    if len(description) > MAX_EVENT_DESCRIPTION:
        raise ValueError(
            f"{label}_description deve ter no máximo {MAX_EVENT_DESCRIPTION} caracteres"
        )
    if not isinstance(color, int) or isinstance(color, bool) or not 0 <= color <= 0xFFFFFF:
        raise ValueError(f"{label}_color deve ser inteiro entre 0 e 16777215")
    if image_url and (
        len(image_url) > MAX_EVENT_IMAGE_URL
        or not image_url.startswith(("https://", "http://"))
    ):
        raise ValueError(f"{label}_image_url deve ser URL http(s) válida ou vazio")


def _optional_id(raw: object) -> int | None:
    """Snowflake opcional vindo do JSON (número ou texto); vazio = None."""
    if raw in (None, ""):
        return None
    return int(raw)  # type: ignore[arg-type]


@dataclass(frozen=True)
class GuildConfig:
    """Preferências da Sophia num servidor específico (``guild_id``)."""

    guild_id: int
    guild_name: str = ""
    prefix: str = "!"
    commands_enabled: bool = True
    # Toggle por comando neste servidor (tela de comandos do painel):
    # IDs do catálogo desligados; vazio = todos ligados. O bot respeita
    # na execução; commands_enabled=False desliga todos de uma vez.
    disabled_commands: tuple[str, ...] = ()
    mention_reply_enabled: bool = True
    button_roles_enabled: bool = True
    reaction_roles_enabled: bool = True
    welcome_enabled: bool = False  # padrão seguro: sem mensagem automática
    # Mensagem personalizada ao mencionar a Sophia (vazio = ajuda padrão).
    # Editável no painel de administração; presença é global (ambiente).
    mention_message: str = ""
    # Anti-spam (Sr. Cléo, 2026-12-16): a Sophia só responde a menção no
    # canal indicado aqui; sem canal configurado, não responde a menção
    # em servidor nenhum (comandos com prefixo seguem normais).
    mention_channel_id: int | None = None
    # Eventos de entrada/saída de membros: em qual canal cada embed vai e
    # como ele é (título/descrição com {usuario}/{servidor}, cor, imagem).
    # Sem canal definido, nada é postado mesmo com o toggle ligado.
    welcome_channel_id: int | None = None
    welcome_title: str = DEFAULT_WELCOME_TITLE
    welcome_description: str = DEFAULT_WELCOME_DESCRIPTION
    welcome_color: int = DEFAULT_WELCOME_COLOR
    welcome_image_url: str = ""
    farewell_enabled: bool = False
    farewell_channel_id: int | None = None
    farewell_title: str = DEFAULT_FAREWELL_TITLE
    farewell_description: str = DEFAULT_FAREWELL_DESCRIPTION
    farewell_color: int = DEFAULT_FAREWELL_COLOR
    farewell_image_url: str = ""
    active: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.guild_id, int) or self.guild_id <= 0:
            raise ValueError(f"guild_id deve ser inteiro positivo: {self.guild_id!r}")
        validate_prefix(self.prefix)
        # Normaliza (ordem do catálogo, sem duplicar) e valida os IDs.
        object.__setattr__(
            self, "disabled_commands",
            validate_disabled_commands(list(self.disabled_commands)),
        )
        if self.mention_channel_id is not None and (
            not isinstance(self.mention_channel_id, int)
            or isinstance(self.mention_channel_id, bool)
            or self.mention_channel_id <= 0
        ):
            raise ValueError("mention_channel_id deve ser inteiro positivo ou null")
        if len(self.mention_message) > 500:
            raise ValueError("mention_message deve ter no máximo 500 caracteres")
        _validate_event_fields(
            channel_id=self.welcome_channel_id, title=self.welcome_title,
            description=self.welcome_description, color=self.welcome_color,
            image_url=self.welcome_image_url, label="welcome",
        )
        _validate_event_fields(
            channel_id=self.farewell_channel_id, title=self.farewell_title,
            description=self.farewell_description, color=self.farewell_color,
            image_url=self.farewell_image_url, label="farewell",
        )

    @classmethod
    def defaults(cls, guild_id: int, guild_name: str = "", prefix: str = "!") -> GuildConfig:
        """Configuração de um servidor recém-chegado (padrões seguros)."""
        return cls(guild_id=guild_id, guild_name=guild_name, prefix=validate_prefix(prefix))

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["disabled_commands"] = list(self.disabled_commands)
        return data

    def command_enabled(self, command_id: str) -> bool:
        """Comando ligado neste servidor? (geral + toggle por comando)."""
        return self.commands_enabled and command_id not in self.disabled_commands

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> GuildConfig:
        return cls(
            guild_id=int(data["guild_id"]),  # type: ignore[arg-type]
            guild_name=str(data.get("guild_name", "")),
            prefix=str(data.get("prefix", "!")),
            commands_enabled=bool(data.get("commands_enabled", True)),
            disabled_commands=validate_disabled_commands(
                data.get("disabled_commands") or []),
            mention_reply_enabled=bool(data.get("mention_reply_enabled", True)),
            button_roles_enabled=bool(data.get("button_roles_enabled", True)),
            reaction_roles_enabled=bool(data.get("reaction_roles_enabled", True)),
            welcome_enabled=bool(data.get("welcome_enabled", False)),
            mention_message=str(data.get("mention_message", "")),
            mention_channel_id=_optional_id(data.get("mention_channel_id")),
            welcome_channel_id=_optional_id(data.get("welcome_channel_id")),
            welcome_title=str(data.get("welcome_title") or DEFAULT_WELCOME_TITLE),
            welcome_description=str(
                data.get("welcome_description") or DEFAULT_WELCOME_DESCRIPTION
            ),
            welcome_color=int(data.get("welcome_color", DEFAULT_WELCOME_COLOR)),  # type: ignore[arg-type]
            welcome_image_url=str(data.get("welcome_image_url", "")),
            farewell_enabled=bool(data.get("farewell_enabled", False)),
            farewell_channel_id=_optional_id(data.get("farewell_channel_id")),
            farewell_title=str(data.get("farewell_title") or DEFAULT_FAREWELL_TITLE),
            farewell_description=str(
                data.get("farewell_description") or DEFAULT_FAREWELL_DESCRIPTION
            ),
            farewell_color=int(data.get("farewell_color", DEFAULT_FAREWELL_COLOR)),  # type: ignore[arg-type]
            farewell_image_url=str(data.get("farewell_image_url", "")),
            active=bool(data.get("active", True)),
        )


class GuildConfigRepository(Protocol):
    """Porta de persistência das configurações por servidor (Repository)."""

    def get(self, guild_id: int) -> GuildConfig | None: ...
    def save(self, config: GuildConfig) -> None: ...
    def list_all(self) -> list[GuildConfig]: ...


class InMemoryGuildConfigRepository:
    """Repository em memória (testes/desenvolvimento)."""

    def __init__(self, configs: Iterable[GuildConfig] = ()) -> None:
        self._configs = {config.guild_id: config for config in configs}
        self._lock = threading.Lock()

    def get(self, guild_id: int) -> GuildConfig | None:
        with self._lock:
            return self._configs.get(guild_id)

    def save(self, config: GuildConfig) -> None:
        with self._lock:
            self._configs[config.guild_id] = config

    def list_all(self) -> list[GuildConfig]:
        with self._lock:
            return [self._configs[key] for key in sorted(self._configs)]


class JsonFileGuildConfigRepository:
    """Repository em JSON local (escrita atômica), um objeto por guild_id.

    Formato: ``{"<guild_id>": { ...GuildConfig... }, ...}`` — fácil de
    inspecionar/editar à mão e de migrar para banco depois.
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = threading.Lock()
        self._configs: dict[int, GuildConfig] = {}
        self._load()

    def _load(self) -> None:
        """(Re)lê o arquivo: painel e bot são processos separados que
        compartilham este JSON; recarregar evita sobrescrever o outro."""
        self._configs = {}
        if self._path.exists():
            raw = self._path.read_text(encoding="utf-8").strip()
            if raw:
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"arquivo de configurações por servidor inválido: {self._path} ({exc})"
                    ) from exc
                if not isinstance(data, dict):
                    raise ValueError(
                        f"arquivo de configurações por servidor inválido: {self._path} "
                        "(esperado um objeto JSON por guild_id)"
                    )
                for item in data.values():
                    config = GuildConfig.from_dict(item)
                    self._configs[config.guild_id] = config

    def _persist(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            str(key): self._configs[key].to_dict() for key in sorted(self._configs)
        }
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self._path)

    def get(self, guild_id: int) -> GuildConfig | None:
        with self._lock:
            self._load()
            return self._configs.get(guild_id)

    def save(self, config: GuildConfig) -> None:
        with self._lock:
            self._load()
            self._configs[config.guild_id] = config
            self._persist()

    def list_all(self) -> list[GuildConfig]:
        with self._lock:
            self._load()
            return [self._configs[key] for key in sorted(self._configs)]


class GuildConfigService:
    """Regras multi-servidor: entrada, saída e leitura das preferências."""

    def __init__(
        self,
        repository: GuildConfigRepository,
        default_prefix: str = "!",
    ) -> None:
        self._repository = repository
        self._default_prefix = validate_prefix(default_prefix)

    def list_all(self) -> list[GuildConfig]:
        """Todas as configs conhecidas (dashboard do time, somente leitura)."""
        return self._repository.list_all()

    def get_or_create(self, guild_id: int, guild_name: str = "") -> GuildConfig:
        """Config do servidor; cria com padrões seguros se ainda não existir.

        Servidor conhecido mas inativo (saiu e voltou) é reativado mantendo
        as preferências anteriores.
        """
        existing = self._repository.get(guild_id)
        if existing is None:
            config = GuildConfig.defaults(guild_id, guild_name, self._default_prefix)
            self._repository.save(config)
            return config
        if not existing.active or (guild_name and guild_name != existing.guild_name):
            updated = replace(
                existing, active=True, guild_name=guild_name or existing.guild_name
            )
            self._repository.save(updated)
            return updated
        return existing

    def on_guild_join(self, guild_id: int, guild_name: str = "") -> GuildConfig:
        """Sophia entrou num servidor: garante a configuração (idempotente)."""
        return self.get_or_create(guild_id, guild_name)

    def on_guild_remove(self, guild_id: int) -> GuildConfig | None:
        """Sophia saiu/foi removida: marca inativa, sem apagar preferências."""
        existing = self._repository.get(guild_id)
        if existing is None or not existing.active:
            return existing
        updated = replace(existing, active=False)
        self._repository.save(updated)
        return updated

    def set_prefix(self, guild_id: int, prefix: str, guild_name: str = "") -> GuildConfig:
        """Troca o prefixo só daquele servidor (validado)."""
        config = self.get_or_create(guild_id, guild_name)
        updated = replace(config, prefix=validate_prefix(prefix))
        self._repository.save(updated)
        return updated

    def update(self, guild_id: int, guild_name: str = "", **changes: object) -> GuildConfig:
        """Atualiza preferências do servidor (painel), validando no domínio."""
        allowed = {
            "prefix", "commands_enabled", "disabled_commands",
            "mention_reply_enabled",
            "button_roles_enabled", "reaction_roles_enabled",
            "welcome_enabled", "mention_message", "mention_channel_id",
            "welcome_channel_id", "welcome_title", "welcome_description",
            "welcome_color", "welcome_image_url",
            "farewell_enabled", "farewell_channel_id", "farewell_title",
            "farewell_description", "farewell_color", "farewell_image_url",
        }
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"campos não editáveis: {', '.join(sorted(unknown))}")
        config = self.get_or_create(guild_id, guild_name)
        if "prefix" in changes:
            changes["prefix"] = validate_prefix(str(changes["prefix"]))
        updated = replace(config, **changes)  # type: ignore[arg-type]
        self._repository.save(updated)
        return updated

    def list_active(self) -> list[GuildConfig]:
        return [config for config in self._repository.list_all() if config.active]
