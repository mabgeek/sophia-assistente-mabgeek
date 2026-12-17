"""Configuração do SSO somente por variáveis de ambiente (sem segredos no código)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

CLIENT_ID_ENV = "DISCORD_CLIENT_ID"
CLIENT_SECRET_ENV = "DISCORD_CLIENT_SECRET"
REDIRECT_URI_ENV = "DISCORD_REDIRECT_URI"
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
    session_ttl_seconds: int = DEFAULT_SESSION_TTL_SECONDS
    cookie_secure: bool = True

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
        return self.redirect_uri.strip().endswith("/auth/discord/callback")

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
        cookie_secure = (values[REDIRECT_URI_ENV].lower().startswith("https://")
                         if not secure_raw else secure_raw not in ("0", "false", "no", "off"))
        return cls(
            client_id=values[CLIENT_ID_ENV],
            client_secret=values[CLIENT_SECRET_ENV],
            redirect_uri=values[REDIRECT_URI_ENV],
            session_secret=values[SESSION_SECRET_ENV],
            scopes=scopes or DEFAULT_SCOPES,
            session_ttl_seconds=int(ttl_raw) if ttl_raw else DEFAULT_SESSION_TTL_SECONDS,
            cookie_secure=cookie_secure,
        )
