"""Adaptador OAuth2 do Discord: authorize URL, troca de code e /users/@me.

Transporte injetável (mesmo padrão do cliente somente leitura), para testes
sem rede real. O client_secret só sai do back-end, no POST de troca do code;
nunca vai para o navegador nem é logado.
"""

from __future__ import annotations

import json
import urllib.parse
from dataclasses import dataclass, field

from ..client import API_BASE, USER_AGENT, HttpRequest, Transport, _urllib_transport
from .config import SsoConfig
from .domain import DiscordUser, UserGuild

AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
TOKEN_PATH = "/oauth2/token"
CURRENT_USER_PATH = "/users/@me"
CURRENT_USER_GUILDS_PATH = "/users/@me/guilds"


class OAuthError(RuntimeError):
    """Falha no fluxo OAuth2 (resposta inválida ou erro do Discord)."""


@dataclass(frozen=True)
class OAuthTokens:
    """Tokens devolvidos pelo Discord; access_token nunca é exposto no repr."""

    access_token: str = field(repr=False)
    token_type: str = "Bearer"
    expires_in: int = 0
    refresh_token: str | None = field(default=None, repr=False)
    scope: str = ""


class DiscordOAuthClient:
    """Cliente OAuth2 (authorization code grant) da aplicação da Sophia."""

    def __init__(
        self,
        config: SsoConfig,
        *,
        transport: Transport | None = None,
        api_base: str = API_BASE,
    ) -> None:
        self._config = config
        self._transport = transport or _urllib_transport
        self._api_base = api_base.rstrip("/")

    def _selected_redirect_uri(self, redirect_uri: str | None) -> str:
        selected = (redirect_uri or self._config.redirect_uri).strip()
        if selected not in self._config.allowed_redirect_uris:
            raise OAuthError("Redirect URI fora da allowlist do SSO.")
        return selected

    def authorize_url(self, state: str, redirect_uri: str | None = None) -> str:
        """URL para onde o navegador é redirecionado para o login no Discord."""
        params = {
            "client_id": self._config.client_id,
            "redirect_uri": self._selected_redirect_uri(redirect_uri),
            "response_type": "code",
            "scope": " ".join(self._config.scopes),
            "state": state,
        }
        return f"{AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"

    def exchange_code(
        self, code: str, redirect_uri: str | None = None
    ) -> OAuthTokens:
        """Troca o authorization code por tokens (back-end, com secret).

        O ``redirect_uri`` precisa ser idêntico ao do authorize (mesmo host
        do cookie de state); o Discord recusa a troca se divergir.
        """
        return self._token_request(
            {"grant_type": "authorization_code", "code": code,
             "redirect_uri": self._selected_redirect_uri(redirect_uri)}
        )

    def refresh_tokens(self, refresh_token: str) -> OAuthTokens:
        """Renova access/refresh token sem novo login (grant refresh_token).

        É o que mantém a sessão útil por todo o tempo: o access token do
        Discord expira, mas a sessão da Sophia (rolante, no servidor)
        renova os tokens no back-end. Refresh revogado/expirado volta como
        erro HTTP do Discord e encerra a sessão.
        """
        if not refresh_token:
            raise OAuthError("Sessão sem refresh token; refaça o login.")
        return self._token_request(
            {"grant_type": "refresh_token", "refresh_token": refresh_token}
        )

    def _token_request(self, grant: dict[str, str]) -> OAuthTokens:
        form = urllib.parse.urlencode(
            {
                "client_id": self._config.client_id,
                "client_secret": self._config.client_secret,
                **grant,
            }
        ).encode()
        request = HttpRequest(
            method="POST",
            url=f"{self._api_base}{TOKEN_PATH}",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
            body=form,
        )
        data = self._json(request)
        if not data.get("access_token"):
            raise OAuthError("Discord não devolveu access_token.")
        scopes = tuple(str(data.get("scope", "")).split())
        if scopes and ("identify" not in scopes or not set(scopes) <= {"identify", "guilds"}):
            # Login nunca vira convite do bot, nem via refresh.
            raise OAuthError("Discord devolveu escopos fora do SSO (identify/guilds).")
        return OAuthTokens(
            access_token=data["access_token"],
            token_type=data.get("token_type", "Bearer"),
            expires_in=int(data.get("expires_in", 0)),
            refresh_token=data.get("refresh_token"),
            scope=data.get("scope", ""),
        )

    def current_user(self, access_token: str) -> DiscordUser:
        """Lê o usuário autenticado em GET /users/@me (escopo identify)."""
        request = HttpRequest(
            method="GET",
            url=f"{self._api_base}{CURRENT_USER_PATH}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
        )
        return DiscordUser.from_dict(self._json(request))

    def current_user_guilds(self, access_token: str) -> list[UserGuild]:
        """Servidores do usuário autenticado (escopo ``guilds``), somente leitura."""
        request = HttpRequest(
            method="GET",
            url=f"{self._api_base}{CURRENT_USER_GUILDS_PATH}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
        )
        try:
            data = json.loads(self._transport(request).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise OAuthError("Resposta inválida do Discord ao listar servidores.") from exc
        if not isinstance(data, list):
            raise OAuthError("Resposta inesperada do Discord ao listar servidores.")
        return [UserGuild.from_dict(item) for item in data]

    def _json(self, request: HttpRequest) -> dict:
        try:
            data = json.loads(self._transport(request).decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise OAuthError("Resposta inválida do Discord no fluxo OAuth2.") from exc
        if not isinstance(data, dict):
            raise OAuthError("Resposta inesperada do Discord no fluxo OAuth2.")
        return data
