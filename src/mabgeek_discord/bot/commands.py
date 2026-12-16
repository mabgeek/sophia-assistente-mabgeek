"""Catálogo de comandos do bot e toggle por servidor (``guild_id``).

Fonte única do que o painel lista na tela de comandos e do que o bot
executa: o front só renderiza este catálogo com o estado ``enabled``
persistido na :class:`~.guilds.GuildConfig` do servidor — sem estado
local paralelo. Comando fora do catálogo não pode ser desligado (nem
inventado pelo front); comando novo entra aqui e já nasce ligável/
desligável por servidor.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CommandInfo:
    """Um comando real do bot, como o painel deve apresentá-lo."""

    id: str
    label: str
    description: str
    category: str
    usage: str

    def to_dict(self, *, enabled: bool = True) -> dict[str, object]:
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "category": self.category,
            "usage": self.usage,
            "enabled": enabled,
        }


COMMAND_CATALOG: tuple[CommandInfo, ...] = (
    CommandInfo("ping", "Ping", "Testa se a Sophia está online e mostra a latência.",
                "utilidades", "{prefix}ping"),
    CommandInfo("status", "Status", "Mostra o status da Sophia e quantos servidores ela atende.",
                "utilidades", "{prefix}status"),
    CommandInfo("help", "Ajuda", "Lista os comandos disponíveis neste servidor.",
                "utilidades", "{prefix}help"),
    CommandInfo(
        "embed", "Embed",
        "Publica um embed único (título, descrição, campos, imagem, rodapé e cor). "
        "Só quem pode gerenciar mensagens/servidor.",
        "conteudo", "{prefix}embed Título | Descrição | cor: #5865F2",
    ),
)

COMMAND_IDS: tuple[str, ...] = tuple(command.id for command in COMMAND_CATALOG)
COMMANDS_BY_ID = {command.id: command for command in COMMAND_CATALOG}


def validate_disabled_commands(raw: object) -> tuple[str, ...]:
    """Normaliza/valida a lista de comandos desligados de um servidor.

    Aceita lista/tupla de IDs do catálogo (sem duplicar, ordem do
    catálogo); qualquer ID desconhecido é erro — o painel nunca grava
    comando que o bot não conhece.
    """
    if raw is None:
        return ()
    if isinstance(raw, str) or not isinstance(raw, (list, tuple)):
        raise ValueError("disabled_commands deve ser uma lista de IDs de comando")
    unknown = [str(item) for item in raw if str(item) not in COMMANDS_BY_ID]
    if unknown:
        raise ValueError(
            f"comandos desconhecidos: {', '.join(sorted(set(unknown)))} "
            f"(válidos: {', '.join(COMMAND_IDS)})"
        )
    disabled = {str(item) for item in raw}
    return tuple(command_id for command_id in COMMAND_IDS if command_id in disabled)


def command_catalog_payload(
    *, disabled_commands: tuple[str, ...] = (), prefix: str = "!",
    commands_enabled: bool = True,
) -> dict[str, object]:
    """Contrato da tela de comandos: catálogo + estado real do servidor."""
    disabled = set(disabled_commands)
    return {
        "commands_enabled": commands_enabled,
        "prefix": prefix,
        "commands": [
            {
                **command.to_dict(enabled=command.id not in disabled),
                "usage": command.usage.format(prefix=prefix),
            }
            for command in COMMAND_CATALOG
        ],
        "disabled_commands": [c for c in COMMAND_IDS if c in disabled],
    }
