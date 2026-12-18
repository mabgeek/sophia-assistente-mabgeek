"""Link de convite OAuth2 da Sophia: qualquer servidor pode adicionar o bot.

Domínio puro (sem rede, sem token): monta a URL oficial
``https://discord.com/oauth2/authorize`` com os escopos ``bot`` +
``applications.commands`` e **permissões completas** (``Administrator``,
decisão da Rebeca em 2026-12-18: “PERMITIR TUDO”), para a Sophia funcionar
em todos os módulos sem travar por falta de permissão no servidor.
Quem convida precisa ter a permissão *Gerenciar servidor* no servidor de
destino, e o Discord mostra exatamente o que está sendo pedido.

Para o convite funcionar fora da conta dona da aplicação, o bot precisa estar
público: Developer Portal → aplicação Sophia → Bot → **Public Bot** ligado
(e *Requires OAuth2 Code Grant* desligado). Ver ``docs/multi-server.md``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntFlag
from urllib.parse import quote, urlencode

AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
INVITE_SCOPES = ("bot", "applications.commands")


class BotPermission(IntFlag):
    """Bits oficiais de permissão do Discord usados pela Sophia."""

    ADMINISTRATOR = 1 << 3
    KICK_MEMBERS = 1 << 1
    BAN_MEMBERS = 1 << 2
    ADD_REACTIONS = 1 << 6
    VIEW_CHANNEL = 1 << 10
    SEND_MESSAGES = 1 << 11
    MANAGE_MESSAGES = 1 << 13
    EMBED_LINKS = 1 << 14
    READ_MESSAGE_HISTORY = 1 << 16
    MANAGE_ROLES = 1 << 28
    USE_APPLICATION_COMMANDS = 1 << 31
    MODERATE_MEMBERS = 1 << 40  # timeout do módulo Moderação


#: Permissão de administrador: no Discord, concede TODAS as permissões
#: (inclusive futuras) e ignora overwrites de canal.
ADMINISTRATOR = int(BotPermission.ADMINISTRATOR)

#: Convite padrão com permissões completas (Administrator = permitir tudo),
#: autorizado pela Rebeca em 2026-12-18. Quem convida revisa e confirma na
#: tela oficial do Discord antes de a Sophia entrar no servidor.
DEFAULT_PERMISSIONS = BotPermission.ADMINISTRATOR

_PERMISSION_REASONS_PT_BR: dict[BotPermission, str] = {
    BotPermission.ADMINISTRATOR: (
        "permissões completas para todos os módulos da Sophia "
        "(moderação, cargos, canais, mensagens e voz) sem travar por falta "
        "de permissão — permitir tudo, autorizado pela Rebeca"
    ),
    BotPermission.KICK_MEMBERS: "remover membro na ação de moderação do painel",
    BotPermission.BAN_MEMBERS: "banir membro na ação de moderação do painel",
    BotPermission.MODERATE_MEMBERS: "silenciar membro (timeout) pelo módulo Moderação",
    BotPermission.ADD_REACTIONS: "adicionar as reações dos painéis de cargos por reação",
    BotPermission.VIEW_CHANNEL: "enxergar os canais onde a Sophia vai atuar",
    BotPermission.SEND_MESSAGES: "responder comandos (!ping/!status/!help) e menções",
    BotPermission.MANAGE_MESSAGES: (
        "remover a reação do membro nos modos verify/drop de cargos por "
        "reação e apagar mensagem barrada pelo automod"
    ),
    BotPermission.EMBED_LINKS: "enviar respostas e embeds formatados",
    BotPermission.READ_MESSAGE_HISTORY: "ler o contexto recente das conversas",
    BotPermission.MANAGE_ROLES: "dar/remover cargos (button roles e cargos por reação)",
    BotPermission.USE_APPLICATION_COMMANDS: "comandos de barra (slash commands)",
}


@dataclass(frozen=True)
class PermissionDetail:
    """Uma permissão pedida no convite, com o porquê (pt-BR)."""

    name: str
    value: int
    reason_pt_br: str


def permission_details(
    permissions: BotPermission = DEFAULT_PERMISSIONS,
) -> list[PermissionDetail]:
    """Detalha cada permissão do conjunto, para CLI/documentação."""
    return [
        PermissionDetail(
            name=permission.name.lower(),
            value=int(permission),
            reason_pt_br=_PERMISSION_REASONS_PT_BR[permission],
        )
        for permission in BotPermission
        if permission in permissions
    ]


def validate_client_id(client_id: str | int) -> str:
    """Valida o Client ID (snowflake numérico) e devolve como texto.

    O Client ID é público (vai na URL de convite) — não é segredo. Quem é
    segredo é o token do bot, que nunca entra nesta URL.
    """
    text = str(client_id).strip()
    if not text.isdigit() or not 17 <= len(text) <= 20:
        raise ValueError(
            "Client ID inválido: esperado o número da aplicação no Discord "
            "Developer Portal (OAuth2 → General → Client ID), "
            "via --client-id ou variável DISCORD_CLIENT_ID."
        )
    return text


def build_invite_url(
    client_id: str | int,
    permissions: BotPermission = DEFAULT_PERMISSIONS,
    scopes: tuple[str, ...] = INVITE_SCOPES,
) -> str:
    """Monta o link de convite para adicionar a Sophia a qualquer servidor."""
    query = urlencode(
        {
            "client_id": validate_client_id(client_id),
            "permissions": int(permissions),
            "scope": " ".join(scopes),
        },
        quote_via=quote,
    )
    return f"{AUTHORIZE_URL}?{query}"


@dataclass(frozen=True)
class InviteLink:
    """Convite pronto para compartilhar (CLI/painel), sem nenhum segredo."""

    url: str
    client_id: str
    scopes: tuple[str, ...]
    permissions: int

    def to_dict(self) -> dict[str, object]:
        return {
            "invite_url": self.url,
            "client_id": self.client_id,
            "scopes": list(self.scopes),
            "permissions": self.permissions,
            "permission_names": [detail.name for detail in permission_details(
                BotPermission(self.permissions)
            )],
        }


def create_invite_link(client_id: str | int) -> InviteLink:
    """Service fino: valida o Client ID e devolve o convite padrão."""
    validated = validate_client_id(client_id)
    return InviteLink(
        url=build_invite_url(validated),
        client_id=validated,
        scopes=INVITE_SCOPES,
        permissions=int(DEFAULT_PERMISSIONS),
    )
