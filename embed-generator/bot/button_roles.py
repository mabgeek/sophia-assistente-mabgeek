"""Button roles da Sophia (MabGeek) — fase 2 do gerador de embeds.

Lado do bot dos botões de ação criados no gerador: ao clicar num botão com
``custom_id`` no padrão ``sophia:role:<slug>``, o membro ganha o cargo
associado; clicando de novo, perde (toggle).

Arquitetura (design patterns, padrão provisório MabGeek):

- **Repository** — persistência das atribuições ``custom_id -> role_id``
  (:class:`RoleBindingRepository`, com implementações em memória e em JSON).
- **Service** — regra de negócio pura de alternar o cargo
  (:class:`RoleToggleService`), sem depender do discord.py.
- **Handler/Adapter** — :class:`ButtonRoleInteractionHandler` traduz uma
  interação (qualquer objeto com a "porta" :class:`MemberPort`) para o
  service; :func:`build_discord_cog` é o adaptador fino para discord.py,
  com import preguiçoso — os testes rodam sem discord.py instalado.

Sem segredos neste módulo: o token do bot nunca passa por aqui; a
configuração vem de variáveis de ambiente (ver ``bot/README.md``).
"""

from __future__ import annotations

import json
import os
import re
import threading
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Iterable, Mapping, Optional, Protocol

__all__ = [
    "CUSTOM_ID_PREFIX",
    "ButtonRoleInteractionHandler",
    "InMemoryRoleBindingRepository",
    "InvalidCustomIdError",
    "JsonFileRoleBindingRepository",
    "MemberPort",
    "RoleBinding",
    "RoleBindingRepository",
    "RoleToggleResult",
    "RoleToggleService",
    "ToggleAction",
    "UnknownCustomIdError",
    "build_discord_cog",
    "create_repository_from_env",
    "is_button_role_custom_id",
    "make_custom_id",
    "parse_custom_id",
]

#: Prefixo dos custom_id de button roles gerados pela ferramenta web.
CUSTOM_ID_PREFIX = "sophia:role:"

# slug: letras minúsculas, dígitos, hífen e underscore (nomenclatura internacional)
_SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
# Limite oficial do Discord para custom_id.
_MAX_CUSTOM_ID_LENGTH = 100


class InvalidCustomIdError(ValueError):
    """custom_id fora do padrão ``sophia:role:<slug>``."""


class UnknownCustomIdError(KeyError):
    """custom_id válido, mas sem cargo associado no repositório."""


def make_custom_id(slug: str) -> str:
    """Monta o custom_id de um button role a partir do slug (ex.: ``eventos``)."""
    if not _SLUG_PATTERN.match(slug or ""):
        raise InvalidCustomIdError(
            f"slug inválido: {slug!r} (use minúsculas, dígitos, '-' e '_')"
        )
    return CUSTOM_ID_PREFIX + slug


def parse_custom_id(custom_id: str) -> str:
    """Valida o custom_id e devolve o slug; levanta InvalidCustomIdError se inválido."""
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


def is_button_role_custom_id(custom_id: Optional[str]) -> bool:
    """True se o custom_id segue o padrão de button role (sem levantar exceção)."""
    try:
        parse_custom_id(custom_id or "")
    except InvalidCustomIdError:
        return False
    return True


@dataclass(frozen=True)
class RoleBinding:
    """Associação entre um botão (custom_id) e um cargo do Discord (role_id)."""

    custom_id: str
    role_id: int
    label: str = ""

    def __post_init__(self) -> None:
        parse_custom_id(self.custom_id)  # valida o padrão na criação
        if not isinstance(self.role_id, int) or self.role_id <= 0:
            raise ValueError(f"role_id deve ser inteiro positivo: {self.role_id!r}")


class RoleBindingRepository(Protocol):
    """Porta de persistência das atribuições botão -> cargo (Repository)."""

    def get(self, custom_id: str) -> Optional[RoleBinding]:
        """Devolve a atribuição do custom_id, ou None se não existir."""
        ...

    def save(self, binding: RoleBinding) -> None:
        """Cria ou atualiza uma atribuição."""
        ...

    def delete(self, custom_id: str) -> bool:
        """Remove a atribuição; True se existia."""
        ...

    def list_all(self) -> list[RoleBinding]:
        """Todas as atribuições, ordenadas por custom_id."""
        ...


class InMemoryRoleBindingRepository:
    """Repository em memória — útil para testes e desenvolvimento local."""

    def __init__(self, bindings: Iterable[RoleBinding] = ()) -> None:
        self._bindings: dict[str, RoleBinding] = {b.custom_id: b for b in bindings}
        self._lock = threading.Lock()

    def get(self, custom_id: str) -> Optional[RoleBinding]:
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
    """Repository persistido num arquivo JSON (escrita atômica via arquivo temporário).

    Formato: lista de objetos ``{"custom_id": ..., "role_id": ..., "label": ...}``.
    """

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = threading.Lock()
        self._bindings: dict[str, RoleBinding] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        raw = json.loads(self._path.read_text(encoding="utf-8") or "[]")
        for item in raw:
            binding = RoleBinding(
                custom_id=item["custom_id"],
                role_id=int(item["role_id"]),
                label=item.get("label", ""),
            )
            self._bindings[binding.custom_id] = binding

    def _persist(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(self._bindings[key]) for key in sorted(self._bindings)]
        tmp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        tmp_path.replace(self._path)  # troca atômica no mesmo filesystem

    def get(self, custom_id: str) -> Optional[RoleBinding]:
        with self._lock:
            return self._bindings.get(custom_id)

    def save(self, binding: RoleBinding) -> None:
        with self._lock:
            self._bindings[binding.custom_id] = binding
            self._persist()

    def delete(self, custom_id: str) -> bool:
        with self._lock:
            if self._bindings.pop(custom_id, None) is None:
                return False
            self._persist()
            return True

    def list_all(self) -> list[RoleBinding]:
        with self._lock:
            return [self._bindings[key] for key in sorted(self._bindings)]


class ToggleAction(Enum):
    """Resultado de alternar um cargo."""

    ADDED = "added"
    REMOVED = "removed"


@dataclass(frozen=True)
class RoleToggleResult:
    """Resultado puro do toggle: ação, cargo e conjunto de cargos atualizado."""

    action: ToggleAction
    custom_id: str
    role_id: int
    updated_role_ids: frozenset[int]

    @property
    def message_pt_br(self) -> str:
        """Mensagem amigável (pt-BR) para responder à interação."""
        if self.action is ToggleAction.ADDED:
            return f"✅ Cargo <@&{self.role_id}> adicionado!"
        return f"✅ Cargo <@&{self.role_id}> removido."


class RoleToggleService:
    """Regra de negócio (Service): alterna o cargo associado ao botão clicado.

    Lógica pura: recebe os ids de cargos atuais do membro e devolve o
    resultado + novo conjunto, sem tocar na API do Discord.
    """

    def __init__(self, repository: RoleBindingRepository) -> None:
        self._repository = repository

    def toggle(self, custom_id: str, current_role_ids: Iterable[int]) -> RoleToggleResult:
        """Alterna o cargo do custom_id para um membro com ``current_role_ids``.

        Levanta InvalidCustomIdError (padrão errado) ou UnknownCustomIdError
        (sem atribuição cadastrada).
        """
        parse_custom_id(custom_id)
        binding = self._repository.get(custom_id)
        if binding is None:
            raise UnknownCustomIdError(custom_id)
        roles = set(current_role_ids)
        if binding.role_id in roles:
            roles.discard(binding.role_id)
            action = ToggleAction.REMOVED
        else:
            roles.add(binding.role_id)
            action = ToggleAction.ADDED
        return RoleToggleResult(
            action=action,
            custom_id=custom_id,
            role_id=binding.role_id,
            updated_role_ids=frozenset(roles),
        )


class MemberPort(Protocol):
    """Porta mínima de um membro do servidor (adaptável ao discord.py)."""

    @property
    def role_ids(self) -> frozenset[int]:
        """Ids dos cargos atuais do membro."""
        ...

    def add_role(self, role_id: int) -> None:
        """Adiciona um cargo ao membro."""
        ...

    def remove_role(self, role_id: int) -> None:
        """Remove um cargo do membro."""
        ...


class ButtonRoleInteractionHandler:
    """Handler desacoplado: traduz o clique num botão para o service.

    Retorna None para custom_id que não é de button role (outros handlers
    podem cuidar), e o resultado do toggle nos demais casos.
    """

    def __init__(self, service: RoleToggleService) -> None:
        self._service = service

    def handle(self, custom_id: Optional[str], member: MemberPort) -> Optional[RoleToggleResult]:
        """Processa o clique; aplica add/remove no membro via MemberPort."""
        if not is_button_role_custom_id(custom_id):
            return None
        result = self._service.toggle(custom_id or "", member.role_ids)
        if result.action is ToggleAction.ADDED:
            member.add_role(result.role_id)
        else:
            member.remove_role(result.role_id)
        return result


def create_repository_from_env(
    environ: Optional[Mapping[str, str]] = None,
) -> RoleBindingRepository:
    """Cria o repository a partir de variáveis de ambiente (sem segredos).

    - ``SOPHIA_BUTTON_ROLES_FILE``: caminho do JSON de atribuições
      (padrão: ``button_roles.json`` no diretório atual).
    - ``SOPHIA_BUTTON_ROLE_BINDINGS``: JSON opcional com atribuições iniciais,
      ex.: ``[{"custom_id": "sophia:role:eventos", "role_id": 123, "label": "Eventos"}]``.
      Quando presente, semeia/atualiza o repository de arquivo.
    """
    env: Mapping[str, str] = os.environ if environ is None else environ
    path = env.get("SOPHIA_BUTTON_ROLES_FILE", "button_roles.json")
    repository = JsonFileRoleBindingRepository(path)
    seed = env.get("SOPHIA_BUTTON_ROLE_BINDINGS", "").strip()
    if seed:
        for item in json.loads(seed):
            repository.save(
                RoleBinding(
                    custom_id=item["custom_id"],
                    role_id=int(item["role_id"]),
                    label=item.get("label", ""),
                )
            )
    return repository


def build_discord_cog(bot: object, service: RoleToggleService) -> object:
    """Adaptador fino para discord.py (import preguiçoso).

    Registra um listener de ``on_interaction`` que trata cliques em botões
    de button role. Requer, no servidor: permissão **Manage Roles** para a
    Sophia e o cargo dela **acima** dos cargos que ela alterna na hierarquia.
    O token do bot é responsabilidade de quem sobe o processo (variável de
    ambiente própria da Sophia) — nunca fica neste módulo.
    """
    import discord  # noqa: PLC0415 - import preguiçoso de propósito
    from discord.ext import commands  # noqa: PLC0415

    class ButtonRolesCog(commands.Cog):
        """Cog que responde aos cliques nos botões de cargo."""

        def __init__(self, bot_: object, service_: RoleToggleService) -> None:
            self.bot = bot_
            self._service = service_

        @commands.Cog.listener()
        async def on_interaction(self, interaction: "discord.Interaction") -> None:
            if interaction.type is not discord.InteractionType.component:
                return
            custom_id = (interaction.data or {}).get("custom_id")
            if not is_button_role_custom_id(custom_id):
                return
            member = interaction.user
            if not isinstance(member, discord.Member) or interaction.guild is None:
                await interaction.response.send_message(
                    "Este botão só funciona dentro do servidor.", ephemeral=True
                )
                return
            try:
                result = self._service.toggle(
                    custom_id or "", [role.id for role in member.roles]
                )
            except UnknownCustomIdError:
                await interaction.response.send_message(
                    "Este botão ainda não tem um cargo associado. "
                    "Avise a equipe MabGeek, por favor.",
                    ephemeral=True,
                )
                return
            role = interaction.guild.get_role(result.role_id)
            if role is None:
                await interaction.response.send_message(
                    "O cargo deste botão não existe mais no servidor.", ephemeral=True
                )
                return
            if result.action is ToggleAction.ADDED:
                await member.add_roles(role, reason="Button role Sophia")
            else:
                await member.remove_roles(role, reason="Button role Sophia")
            await interaction.response.send_message(
                result.message_pt_br, ephemeral=True
            )

    return ButtonRolesCog(bot, service)
