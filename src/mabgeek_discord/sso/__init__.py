"""SSO da Sophia com Discord (OAuth2): login, callback e sessão segura."""

from .config import MissingSsoConfigError, SsoConfig
from .domain import DiscordUser, Session, UserGuild
from .oauth import DiscordOAuthClient, OAuthError, OAuthTokens
from .service import LoginResult, LoginStart, SsoService
from .session import InvalidSessionError, SessionCodec

__all__ = [
    "DiscordOAuthClient",
    "DiscordUser",
    "InvalidSessionError",
    "LoginResult",
    "LoginStart",
    "MissingSsoConfigError",
    "OAuthError",
    "OAuthTokens",
    "Session",
    "SessionCodec",
    "SsoConfig",
    "SsoService",
    "UserGuild",
]
