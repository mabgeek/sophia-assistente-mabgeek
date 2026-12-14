"""Bot online da Sophia (Gateway do Discord): processo persistente.

Camadas: ``domain`` (comandos/respostas puros), ``config`` (ambiente),
``roles`` (button roles: Repository + Service), ``service`` (regras) e
``adapter`` (discord.py, import preguiçoso). Ver ``docs/bot-online.md``.
"""

from .config import BotConfig
from .domain import BotCommand, IncomingMessage, Reply
from .service import SophiaBotService

__all__ = ["BotCommand", "BotConfig", "IncomingMessage", "Reply", "SophiaBotService"]
