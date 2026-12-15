"""Bot online da Sophia (Gateway do Discord): processo persistente.

Camadas: ``domain`` (comandos/respostas puros), ``config`` (ambiente),
``roles`` (button roles: Repository + Service), ``guilds`` (configuração
por servidor, multi-guild), ``invite`` (link de convite OAuth2),
``reaction_roles`` (cargos por reação), ``service`` (regras) e
``adapter`` (discord.py, import preguiçoso).
Ver ``docs/bot-online.md`` e ``docs/multi-server.md``.
"""

from .config import BotConfig
from .domain import BotCommand, IncomingMessage, Reply
from .guilds import GuildConfig, GuildConfigService
from .invite import InviteLink, build_invite_url, create_invite_link
from .reaction_roles import (
    ReactionRoleMode,
    ReactionRolePanel,
    ReactionRoleService,
)
from .service import SophiaBotService

__all__ = [
    "BotCommand",
    "BotConfig",
    "GuildConfig",
    "GuildConfigService",
    "IncomingMessage",
    "InviteLink",
    "ReactionRoleMode",
    "ReactionRolePanel",
    "ReactionRoleService",
    "Reply",
    "SophiaBotService",
    "build_invite_url",
    "create_invite_link",
]
