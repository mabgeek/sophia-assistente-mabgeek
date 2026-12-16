"""Painel web de administração da Sophia (SSO Discord + config por servidor)."""

from .app import PanelApp
from .config import PanelConfig
from .domain import PanelGuild, PanelValidationError
from .metrics import MetricsRegistry
from .server import build_app, run_panel
from .service import PanelForbiddenError, PanelNotFoundError, PanelService
from .sessions import PanelSession, PanelSessionStore, SessionTokenCipher

__all__ = [
    "PanelApp",
    "PanelConfig",
    "PanelForbiddenError",
    "PanelNotFoundError",
    "MetricsRegistry",
    "PanelGuild",
    "PanelService",
    "PanelSession",
    "PanelSessionStore",
    "SessionTokenCipher",
    "PanelValidationError",
    "build_app",
    "run_panel",
]
