"""Configuração do bot online — somente variáveis de ambiente, sem segredos em código.

- ``DISCORD_BOT_TOKEN`` (obrigatória): token do bot; nunca em arquivo do repo.
- ``SOPHIA_BOT_PREFIX``: prefixo dos comandos (padrão ``!``).
- ``SOPHIA_BOT_PRESENCE``: texto da presença/atividade (padrão MabGeek).
- ``SOPHIA_BOT_MESSAGE_CONTENT``: ``1``/``0`` — intent privilegiada
  *Message Content*; necessária para ler ``!ping`` em servidores. Ative em
  Developer Portal → aplicação Sophia → Bot → Privileged Gateway Intents.
  Com ``0``, o bot ainda responde a menções e botões de cargo.
- ``SOPHIA_BOT_MEMBERS``: ``1``/``0`` (padrão ``1``) — intent privilegiada
  *Server Members*; necessária para os eventos de entrada/saída de membros
  (boas-vindas/despedida). Ative "Server Members Intent" no Developer
  Portal. Se estiver desligada lá, o bot sobe mesmo assim, sem esses
  eventos (log de aviso); com ``0`` aqui, nem tenta pedir a intent.
- ``SOPHIA_BUTTON_ROLES_FILE`` / ``SOPHIA_BUTTON_ROLE_BINDINGS``: mesmas
  variáveis do gerador de embeds (atribuições botão → cargo).
- ``SOPHIA_GUILD_CONFIGS_FILE``: JSON com a configuração por servidor
  (multi-guild; padrão ``guild_configs.json``, fora do Git).
- ``SOPHIA_REACTION_ROLES_FILE``: JSON com os painéis de cargos por reação
  (padrão ``reaction_roles.json``, compartilhado com o painel web).
- ``SOPHIA_STORAGE_BACKEND`` / ``SOPHIA_MONGODB_URI`` /
  ``SOPHIA_DATABASE_URL``: persistência (JSON fallback, MongoDB,
  relacional ou hybrid) — ver ``docs/database.md``.
- ``DISCORD_CLIENT_ID``: só para o comando ``invite-url`` (link de convite);
  é público, diferente do token.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from ..client import MissingTokenError
from .storage import StorageConfig

DEFAULT_PRESENCE = "MabGeek | !help"


@dataclass(frozen=True)
class BotConfig:
    """Configuração imutável do processo do bot."""

    token: str
    prefix: str = "!"
    presence: str = DEFAULT_PRESENCE
    message_content_intent: bool = True
    members_intent: bool = True
    button_roles_file: str = "button_roles.json"
    button_role_bindings: str = ""
    guild_configs_file: str = "guild_configs.json"
    reaction_roles_file: str = "reaction_roles.json"
    # Persistência: JSON (fallback) / MongoDB / relacional / hybrid.
    storage: StorageConfig = field(default_factory=StorageConfig)

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> BotConfig:
        """Monta a config do ambiente; levanta MissingTokenError sem token."""
        env: Mapping[str, str] = os.environ if environ is None else environ
        token = env.get("DISCORD_BOT_TOKEN", "").strip()
        if not token:
            raise MissingTokenError(
                "Variável de ambiente DISCORD_BOT_TOKEN não definida. "
                "Guarde o token do bot no cofre seguro e exporte-o apenas no ambiente."
            )
        prefix = env.get("SOPHIA_BOT_PREFIX", "!").strip() or "!"
        if len(prefix) > 3 or any(ch.isspace() for ch in prefix):
            raise ValueError(f"SOPHIA_BOT_PREFIX inválido: {prefix!r} (1–3 caracteres, sem espaço)")
        flag = env.get("SOPHIA_BOT_MESSAGE_CONTENT", "1").strip().lower()
        members_flag = env.get("SOPHIA_BOT_MEMBERS", "1").strip().lower()
        return cls(
            token=token,
            prefix=prefix,
            presence=env.get("SOPHIA_BOT_PRESENCE", DEFAULT_PRESENCE).strip() or DEFAULT_PRESENCE,
            message_content_intent=flag not in {"0", "false", "no", "off"},
            members_intent=members_flag not in {"0", "false", "no", "off"},
            button_roles_file=env.get("SOPHIA_BUTTON_ROLES_FILE", "button_roles.json"),
            button_role_bindings=env.get("SOPHIA_BUTTON_ROLE_BINDINGS", "").strip(),
            guild_configs_file=env.get("SOPHIA_GUILD_CONFIGS_FILE", "guild_configs.json"),
            reaction_roles_file=env.get("SOPHIA_REACTION_ROLES_FILE", "reaction_roles.json"),
            storage=StorageConfig.from_env(
                env,
                guild_configs_file=env.get(
                    "SOPHIA_GUILD_CONFIGS_FILE", "guild_configs.json"
                ),
                reaction_roles_file=env.get(
                    "SOPHIA_REACTION_ROLES_FILE", "reaction_roles.json"
                ),
                button_roles_file=env.get(
                    "SOPHIA_BUTTON_ROLES_FILE", "button_roles.json"
                ),
                button_role_bindings=env.get("SOPHIA_BUTTON_ROLE_BINDINGS", "").strip(),
            ),
        )

    def safe_summary(self) -> dict[str, object]:
        """Resumo para logs/--check, sem revelar o token."""
        return {
            "prefix": self.prefix,
            "presence": self.presence,
            "message_content_intent": self.message_content_intent,
            "members_intent": self.members_intent,
            "button_roles_file": self.button_roles_file,
            "guild_configs_file": self.guild_configs_file,
            "reaction_roles_file": self.reaction_roles_file,
            **self.storage.safe_summary(),
            "token_defined": bool(self.token),
        }
