"""Serviço de SSO: orquestra authorize → callback → sessão (camada de serviço)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass, field

from ..client import Transport
from .config import SsoConfig
from .domain import DiscordUser, Session
from .oauth import DiscordOAuthClient, OAuthError, OAuthTokens
from .session import InvalidSessionError, SessionCodec


@dataclass(frozen=True)
class LoginStart:
    """Início do login: URL do Discord + state para cookie anti-CSRF."""

    authorize_url: str
    state: str
    redirect_uri: str = ""
    cookie_secure: bool = True


@dataclass(frozen=True)
class LoginResult:
    """Login concluído: usuário, sessão e token do cookie de sessão."""

    user: DiscordUser
    session: Session
    session_token: str
    # Uso exclusivo do back-end (ex.: listar servidores do usuário no
    # painel). Nunca serializar para o navegador nem logar.
    access_token: str = field(default="", repr=False)
    access_token_expires_in: int = 0
    refresh_token: str = field(default="", repr=False)
    scopes: tuple[str, ...] = ()


class SsoService:
    """Fluxo OAuth2 do Discord com sessão assinada da Sophia."""

    def __init__(
        self,
        config: SsoConfig,
        *,
        oauth_client: DiscordOAuthClient | None = None,
        transport: Transport | None = None,
    ) -> None:
        self.config = config
        self.oauth = oauth_client or DiscordOAuthClient(config, transport=transport)
        self._oauth = self.oauth
        self.codec = SessionCodec(config)

    @classmethod
    def from_env(cls, *, transport: Transport | None = None) -> SsoService:
        return cls(SsoConfig.from_env(), transport=transport)

    def begin_login(self, redirect_uri: str | None = None) -> LoginStart:
        selected = (redirect_uri or self.config.redirect_uri).strip()
        state = self.codec.sign_state(secrets.token_urlsafe(32))
        return LoginStart(
            authorize_url=self._oauth.authorize_url(state, selected),
            state=state,
            redirect_uri=selected,
            cookie_secure=self.config.cookie_secure_for(selected),
        )

    def complete_login(
        self, *, code: str | None, state: str | None, expected_state: str | None,
        now: int | None = None, redirect_uri: str | None = None,
    ) -> LoginResult:
        """Valida o state, troca o code no back-end e abre a sessão."""
        if not code:
            raise OAuthError("Callback sem authorization code.")
        if not state or state != expected_state or not self.codec.verify_state(state):
            raise OAuthError("State inválido no callback (possível CSRF); refaça o login.")
        tokens = self._oauth.exchange_code(code, redirect_uri)
        user = self._oauth.current_user(tokens.access_token)
        token, session = self.codec.encode(user, now=now)
        return LoginResult(
            user=user,
            session=session,
            session_token=token,
            access_token=tokens.access_token,
            access_token_expires_in=tokens.expires_in,
            refresh_token=tokens.refresh_token or "",
            scopes=tuple(tokens.scope.split()) or self.config.scopes,
        )

    def refresh_tokens(self, refresh_token: str) -> OAuthTokens:
        """Renova os tokens do Discord da sessão persistida (sem novo login)."""
        return self._oauth.refresh_tokens(refresh_token)

    def current_session(
        self, session_token: str | None, *, now: int | None = None
    ) -> Session:
        """Sessão válida a partir do cookie; levanta InvalidSessionError se não."""
        return self.codec.decode(session_token, now=now)

    def current_user_or_none(
        self, session_token: str | None, *, now: int | None = None
    ) -> DiscordUser | None:
        try:
            return self.current_session(session_token, now=now).user
        except InvalidSessionError:
            return None
