"""Button roles dentro do pacote da Sophia (mesma convenção do gerador de embeds).

Reaproveita a lógica de ``embed-generator/bot/button_roles.py`` (Repository +
Service, ``custom_id`` no padrão ``sophia:role:<slug>``, mesmo arquivo JSON de
atribuições), agora importável pelo processo do bot instalado. O módulo do
gerador continua existindo como ferramenta standalone.
"""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol

CUSTOM_ID_PREFIX = "sophia:role:"
_SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_MAX_CUSTOM_ID_LENGTH = 100


class InvalidCustomIdError(ValueError):
    """custom_id fora do padrão ``sophia:role:<slug>``."""


class UnknownCustomIdError(KeyError):
    """custom_id válido, mas sem cargo associado."""


def parse_custom_id(custom_id: str) -> str:
    """Valida o custom_id e devolve o slug."""
    if not custom_id or len(custom_id) > _MAX_CUSTOM_ID_LENGTH:
        raise InvalidCustomIdError(f"custom_id inválido: {custom_id!r}")
    if not custom_id.startswith(CUSTOM_ID_PREFIX):
        raise InvalidCustomIdError(
            f"custom_id fora do padrão {CUSTOM_ID_PREFIX}<slug>: {custom_id!r}"
        )
    slug = custom_id[len(CUSTOM_ID_PREFIX):]
    if not _SLUG_PATTERN.match(slug):
        raise InvalidCustomIdError(f"slug inválido no custom_id: {custom_id!r}")
    return slug


def is_button_role_custom_id(custom_id: str | None) -> bool:
    """True se o custom_id segue o padrão de button role."""
    try:
        parse_custom_id(custom_id or "")
    except InvalidCustomIdError:
        return False
    return True


@dataclass(frozen=True)
class RoleBinding:
    """Associação botão (custom_id) → cargo (role_id)."""

    custom_id: str
    role_id: int
    label: str = ""
    # Servidor dono do cargo (cargos são por servidor). None = legado/global,
    # criado antes do painel; o painel adota ao editar.
    guild_id: int | None = None

    def __post_init__(self) -> None:
        parse_custom_id(self.custom_id)
        if not isinstance(self.role_id, int) or self.role_id <= 0:
            raise ValueError(f"role_id deve ser inteiro positivo: {self.role_id!r}")
        if self.guild_id is not None and (
            not isinstance(self.guild_id, int) or self.guild_id <= 0
        ):
            raise ValueError(f"guild_id deve ser inteiro positivo: {self.guild_id!r}")


class RoleBindingRepository(Protocol):
    """Porta de persistência das atribuições (Repository)."""

    def get(self, custom_id: str) -> RoleBinding | None: ...
    def save(self, binding: RoleBinding) -> None: ...
    def delete(self, custom_id: str) -> bool: ...
    def list_all(self) -> list[RoleBinding]: ...


class InMemoryRoleBindingRepository:
    """Repository em memória (testes/desenvolvimento)."""

    def __init__(self, bindings: Iterable[RoleBinding] = ()) -> None:
        self._bindings = {b.custom_id: b for b in bindings}
        self._lock = threading.Lock()

    def get(self, custom_id: str) -> RoleBinding | None:
        with self._lock:
            return self._bindings.get(custom_id)

    def save(self, binding: RoleBinding) -> None:
        with self._lock:
            self._bindings[binding.custom_id] = binding

    def delete(self, custom_id: str) -> bool:
        with self._lock:
            return self._bindings.pop(custom_id, None) is not None

    def list_all(self) -> list[RoleBinding]:
        with self._lock:
            return [self._bindings[key] for key in sorted(self._bindings)]


class JsonFileRoleBindingRepository:
    """Repository em JSON (escrita atômica); mesmo formato do gerador de embeds."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = threading.Lock()
        self._bindings: dict[str, RoleBinding] = {}
        self._load()

    def _load(self) -> None:
        """(Re)lê o arquivo: painel e bot compartilham este JSON."""
        self._bindings = {}
        if self._path.exists():
            for item in json.loads(self._path.read_text(encoding="utf-8") or "[]"):
                binding = RoleBinding(
                    item["custom_id"],
                    int(item["role_id"]),
                    item.get("label", ""),
                    int(item["guild_id"]) if item.get("guild_id") else None,
                )
                self._bindings[binding.custom_id] = binding

    def _persist(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(self._bindings[key]) for key in sorted(self._bindings)]
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(self._path)

    def get(self, custom_id: str) -> RoleBinding | None:
        with self._lock:
            self._load()
            return self._bindings.get(custom_id)

    def save(self, binding: RoleBinding) -> None:
        with self._lock:
            self._load()
            self._bindings[binding.custom_id] = binding
            self._persist()

    def delete(self, custom_id: str) -> bool:
        with self._lock:
            self._load()
            removed = self._bindings.pop(custom_id, None) is not None
            if removed:
                self._persist()
            return removed

    def list_all(self) -> list[RoleBinding]:
        with self._lock:
            self._load()
            return [self._bindings[key] for key in sorted(self._bindings)]


class ToggleAction(Enum):
    ADDED = "added"
    REMOVED = "removed"


@dataclass(frozen=True)
class RoleToggleResult:
    action: ToggleAction
    custom_id: str
    role_id: int
    updated_role_ids: frozenset[int]

    @property
    def message_pt_br(self) -> str:
        if self.action is ToggleAction.ADDED:
            return f"✅ Cargo <@&{self.role_id}> adicionado!"
        return f"✅ Cargo <@&{self.role_id}> removido."


class RoleToggleService:
    """Regra pura: alterna o cargo do botão clicado (toggle)."""

    def __init__(self, repository: RoleBindingRepository) -> None:
        self._repository = repository

    def toggle(
        self,
        custom_id: str,
        current_role_ids: Iterable[int],
        guild_id: int | None = None,
    ) -> RoleToggleResult:
        parse_custom_id(custom_id)
        binding = self._repository.get(custom_id)
        if binding is None or (
            binding.guild_id is not None
            and guild_id is not None
            and binding.guild_id != guild_id
        ):
            # Botão de outro servidor não alterna cargo aqui.
            raise UnknownCustomIdError(custom_id)
        roles = set(current_role_ids)
        if binding.role_id in roles:
            roles.discard(binding.role_id)
            action = ToggleAction.REMOVED
        else:
            roles.add(binding.role_id)
            action = ToggleAction.ADDED
        return RoleToggleResult(action, custom_id, binding.role_id, frozenset(roles))


def create_repository(file_path: str, seed_json: str = "") -> JsonFileRoleBindingRepository:
    """Cria o repository de arquivo e semeia atribuições opcionais (JSON)."""
    repository = JsonFileRoleBindingRepository(file_path)
    if seed_json.strip():
        for item in json.loads(seed_json):
            repository.save(
                RoleBinding(
                    item["custom_id"],
                    int(item["role_id"]),
                    item.get("label", ""),
                    int(item["guild_id"]) if item.get("guild_id") else None,
                )
            )
    return repository
