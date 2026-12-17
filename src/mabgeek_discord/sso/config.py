"""Configuração do SSO somente por variáveis de ambiente (sem segredos no código)."""

from __future__ import annotations

import os
import re
import urllib.parse
from collections.abc import Mapping
from dataclasses import dataclass, field

CLIENT_ID_ENV = "DISCORD_CLIENT_ID"
CLIENT_SECRET_ENV = "DISCORD_CLIENT_SECRET"
REDIRECT_URI_ENV = "DISCORD_REDIRECT_URI"
REDIRECT_URIS_ENV = "DISCORD_REDIRECT_URIS"
SESSION_SECRET_ENV = "SOPHIA_SESSION_SECRET"
SCOPES_ENV = "DISCORD_OAUTH_SCOPES"
SESSION_TTL_ENV = "SOPHIA_SESSION_TTL_SECONDS"
COOKIE_SECURE_ENV = "SOPHIA_COOKIE_SECURE"

DEFAULT_SCOPES = ("identify", "guilds")  # painel lista os servidores do usuário
DEFAULT_SESSION_TTL_SECONDS = 7 * 24 * 60 * 60  # 7 dias
SESSION_COOKIE_NAME = "sophia_session"
STATE_COOKIE_NAME = "sophia_oauth_state"


class MissingSsoConfigError(RuntimeError):
    """Variável de ambiente obrigatória do SSO não definida."""


@dataclass(frozen=True)
class SsoConfig:
    """Credenciais e parâmetros do OAuth2 do Discord + sessão da Sophia."""

    client_id: str
    client_secret: str = field(repr=False)
    redirect_uri: str = ""
    redirect_uris: tuple[str, ...] = ()
    session_secret: str = field(default="", repr=False)
    scopes: tuple[str, ...] = DEFAULT_SCOPES

    def __post_init__(self) -> None:
        # "Entrar com Discord" é autenticação, nunca convite do bot:
        # escopo `bot` é proibido no SSO (convite é fluxo separado).
        # `identify` identifica o usuário; `guilds` lista os servidores
        # para o RBAC por guild_id. Qualquer outro escopo é recusado.
        allowed = {"identify", "guilds"}
        scopes = tuple(dict.fromkeys(self.scopes))
        if "identify" not in scopes or not set(scopes) <= allowed:
            raise ValueError(
                "Escopos do SSO devem ser apenas 'identify' e/ou 'guilds' "
                "(com 'identify' obrigatório; 'bot' nunca no login)."
            )
        object.__setattr__(self, "scopes", scopes)
        extras = tuple(dict.fromkeys(
            uri.strip() for uri in self.redirect_uris if uri and uri.strip()
        ))
        for uri in extras:
            if uri and not _valid_redirect_uri(uri):
                raise ValueError(
                    "Redirect URI do SSO deve ser http(s)://host/auth/discord/callback "
                    "sem query/fragmento."
                )
        object.__setattr__(self, "redirect_uris", extras)
    session_ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS
    cookie_secure: bool = True
    cookie_secure_override: bool | None = None

    @property
    def allowed_redirect_uris(self) -> tuple[str, ...]:
        """Redirects cadastráveis no Discord (canônico + alternativos)."""
        return tuple(dict.fromkeys(
            uri.strip() for uri in (self.redirect_uri, *self.redirect_uris)
            if uri and uri.strip()
        ))

    @property
    def canonical_origin(self) -> str:
        parsed = urllib.parse.urlparse(self.redirect_uri.strip())
        return f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else ""

    def redirect_uri_for_origin(
        self, scheme: str | None, host: str | None
    ) -> str | None:
        """Redirect do mesmo host do login/callback, se estiver na allowlist.

        O cookie ``sophia_oauth_state`` é host-only (sem ``Domain``): se o
        login começa em um host e o Discord devolve o callback em outro, o
        navegador não envia o cookie e o state sempre falha. Por isso o
        redirect usado no authorize e na troca do code precisa ser o do
        próprio host da requisição — e só hosts explicitamente configurados
        (``DISCORD_REDIRECT_URI``/``DISCORD_REDIRECT_URIS``, cadastrados no
        Developer Portal) são aceitos; ``Host`` arbitrário nunca vira redirect.
        """
        if not host:
            return None
        wanted_host = host.strip().lower()
        wanted_scheme = (scheme or "").strip().lower()
        host_matches = []
        for uri in self.allowed_redirect_uris:
            parsed = urllib.parse.urlparse(uri)
            if parsed.netloc.lower() != wanted_host:
                continue
            if wanted_scheme in ("http", "https"):
                if parsed.scheme.lower() == wanted_scheme:
                    return uri
            else:
                host_matches.append(uri)
        return host_matches[0] if len(host_matches) == 1 else None

    def cookie_secure_for(self, redirect_uri: str | None = None) -> bool:
        """``Secure`` conforme o esquema do redirect realmente usado.

        Override explícito (``SOPHIA_COOKIE_SECURE``) vence; sem override,
        cookie em host HTTPS é ``Secure`` mesmo se o redirect canônico do
        ambiente ainda for HTTP (ex.: DEV nip.io HTTPS × gateway ELB HTTP).
        """
        if self.cookie_secure_override is not None:
            return self.cookie_secure_override
        if not self.cookie_secure:
            return False
        uri = redirect_uri or self.redirect_uri
        return urllib.parse.urlparse(uri).scheme.lower() == "https"

    @property
    def configured(self) -> bool:
        """OAuth pronto para redirecionar? (front fail-closed, 0.8.4)

        Placeholder (ex.: ``PENDENTE_CONFIGURAR``), client_id não
        numérico, segredo ausente ou redirect fora de
        ``/auth/discord/callback`` => ``False`` e o front não
        redireciona ao Discord. Nunca expõe segredo, só o booleano.
        """
        placeholders = {"pendente_configurar", "pendente", "changeme", "todo"}
        values = (self.client_id, self.client_secret, self.redirect_uri,
                  self.session_secret)
        if any(not v.strip() or v.strip().lower() in placeholders
               for v in values):
            return False
        if not self.client_id.strip().isdigit():
            return False
        return bool(self.allowed_redirect_uris) and all(
            _valid_redirect_uri(uri) for uri in self.allowed_redirect_uris
        )

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> SsoConfig:
        source = os.environ if env is None else env
        values = {
            name: (source.get(name) or "").strip()
            for name in (CLIENT_ID_ENV, CLIENT_SECRET_ENV, REDIRECT_URI_ENV, SESSION_SECRET_ENV)
        }
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise MissingSsoConfigError(
                "Configuração do SSO incompleta; defina no ambiente: " + ", ".join(missing)
            )
        scopes = tuple((source.get(SCOPES_ENV) or " ".join(DEFAULT_SCOPES)).split())
        ttl_raw = (source.get(SESSION_TTL_ENV) or "").strip()
        # DEV roda em HTTP no gateway nativo: cookie Secure é descartado pelo
        # navegador, o state some e o callback nunca cria a sessão. Sem
        # override explícito, Secure só quando o redirect é HTTPS.
        secure_raw = (source.get(COOKIE_SECURE_ENV) or "").strip().lower()
        cookie_secure_override = (
            None if not secure_raw
            else secure_raw not in ("0", "false", "no", "off")
        )
        cookie_secure = (values[REDIRECT_URI_ENV].lower().startswith("https://")
                         if cookie_secure_override is None
                         else cookie_secure_override)
        # Hosts alternativos do mesmo ambiente (ex.: DEV atrás de nip.io
        # HTTPS e gateway ELB HTTP): cada um precisa estar cadastrado em
        # OAuth2 -> Redirects; o login usa o redirect do próprio host.
        redirect_uris = tuple(
            uri for uri in re.split(
                r"[\s,]+", (source.get(REDIRECT_URIS_ENV) or "").strip()
            ) if uri
        )
        return cls(
            client_id=values[CLIENT_ID_ENV],
            client_secret=values[CLIENT_SECRET_ENV],
            redirect_uri=values[REDIRECT_URI_ENV],
            session_secret=values[SESSION_SECRET_ENV],
            redirect_uris=redirect_uris,
            scopes=scopes or DEFAULT_SCOPES,
            session_ttl_seconds=int(ttl_raw) if ttl_raw else DEFAULT_SESSION_TTL_SECONDS,
            cookie_secure=cookie_secure,
            cookie_secure_override=cookie_secure_override,
        )


def _valid_redirect_uri(uri: str) -> bool:
    parsed = urllib.parse.urlparse(uri.strip())
    return (
        parsed.scheme.lower() in ("http", "https")
        and bool(parsed.netloc)
        and parsed.path == "/auth/discord/callback"
        and not parsed.query
        and not parsed.fragment
        and "@" not in parsed.netloc
    )
