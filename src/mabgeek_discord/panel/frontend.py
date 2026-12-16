"""Contrato do front-end da Rebeca (PR nº 31) com o back-end Python.

Catálogo puro (sem HTTP/rede) dos módulos do painel: cada módulo declara
se já tem dados reais no back-end ou se ainda é ``not_implemented`` — o
front nunca deve apresentar dado fictício como real. Módulo sem back-end
devolve ``data: null`` e o motivo, em vez de métricas inventadas.

Também ficam aqui o **breadcrumb** (trilha de navegação que o front só
renderiza) e as preferências/estado restaurável do usuário (servidor e
módulo atuais, tema e idioma), persistidos no servidor por usuário e
independentes da sessão/token.

Autorização: tudo é por ``guild_id`` e passa pela mesma regra do painel
(dono/Administrador/Gerenciar servidor + Sophia presente). O login é SSO
Discord (``identify`` + ``guilds``, nunca ``bot``: convite do bot é outro
fluxo, separado do "Entrar com Discord").
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FrontendModule:
    """Um item do menu lateral do front-end e seu estado no back-end."""

    id: str
    label: str
    status: str  # "implemented" | "not_implemented"
    endpoint: str  # template com {guild_id}

    def to_dict(self, guild_id: int | None = None) -> dict[str, Any]:
        endpoint = (
            self.endpoint.format(guild_id=guild_id)
            if guild_id is not None
            else self.endpoint
        )
        return {
            "id": self.id,
            "label": self.label,
            "status": self.status,
            "endpoint": endpoint,
        }


_MODULE = "/api/guilds/{guild_id}/modules/"
FRONTEND_MODULES: tuple[FrontendModule, ...] = (
    FrontendModule("visao-geral", "Visão geral", "implemented", _MODULE + "visao-geral"),
    FrontendModule("comunidade", "Comunidade", "implemented", _MODULE + "comunidade"),
    FrontendModule("moderacao", "Moderação", "not_implemented", _MODULE + "moderacao"),
    FrontendModule("seguranca", "Segurança", "implemented", _MODULE + "seguranca"),
    FrontendModule("suporte", "Suporte", "not_implemented", _MODULE + "suporte"),
    FrontendModule("conteudo", "Conteúdo", "not_implemented", _MODULE + "conteudo"),
    FrontendModule("engajamento", "Engajamento", "implemented", _MODULE + "engajamento"),
    FrontendModule("voz", "Voz", "not_implemented", _MODULE + "voz"),
    FrontendModule("registros", "Registros", "implemented", _MODULE + "registros"),
    FrontendModule("conta", "Conta", "implemented", _MODULE + "conta"),
    FrontendModule("plano", "Plano", "not_implemented", _MODULE + "plano"),
)

MODULES_BY_ID = {module.id: module for module in FRONTEND_MODULES}

# Preços aprovados pelo Sr. Cléo (2026-12-15): catálogo público, não é
# assinatura ativa de nenhum servidor — por isso vão separados de `data`.
PLAN_CATALOG = (
    {"id": "premium-mensal", "label": "Premium mensal", "price_brl": "29.90",
     "period": "month"},
    {"id": "premium-anual", "label": "Premium anual", "price_brl": "25.90",
     "period": "month", "installments": 12},
)


#: Preferências aceitas no estado do usuário (validadas no back-end).
SUPPORTED_THEMES = ("system", "light", "dark")
SUPPORTED_LOCALES = ("pt-BR", "en-US", "es-ES")
DEFAULT_THEME = "system"
DEFAULT_LOCALE = "pt-BR"

#: Regra do Dohko: a fonte da verdade é o servidor. Só persiste o que foi
#: salvo explicitamente via API; se o cliente perder a sessão, alterações
#: não salvas são perdidas — sem rascunho local recuperável (nada de
#: localStorage/sessionStorage para sessão, estado ou formulário).
PERSISTENCE_POLICY = {
    "source": "server",
    "saved_data_restored": True,
    "unsaved_changes_persisted": False,
    "local_draft_recovery": False,
}


def breadcrumb(
    *,
    guild_id: int | str | None = None,
    guild_name: str = "",
    module: FrontendModule | None = None,
) -> list[dict[str, Any]]:
    """Trilha de navegação para o front renderizar (sem montar regra na tela).

    ``Início > Painel de controle > <servidor> > <módulo>``. ``path`` é a
    rota do front-end; ``current`` marca a página atual (último item, sem
    link clicável na renderização). Sem servidor/módulo, para no painel.
    """
    items: list[dict[str, Any]] = [
        {"id": "inicio", "label": "Início", "path": "/", "current": False},
        {
            "id": "painel-de-controle",
            "label": "Painel de controle",
            "path": "/painel",
            "current": guild_id is None,
        },
    ]
    if guild_id is not None:
        items.append(
            {
                "id": "servidor",
                "label": guild_name or str(guild_id),
                "path": f"/painel/servidores/{guild_id}",
                "guild_id": str(guild_id),
                "current": module is None,
            }
        )
        if module is not None:
            items.append(
                {
                    "id": module.id,
                    "label": module.label,
                    "path": f"/painel/servidores/{guild_id}/{module.id}",
                    "guild_id": str(guild_id),
                    "module_id": module.id,
                    "current": True,
                }
            )
    return items


def module_payload(
    module: FrontendModule,
    *,
    guild_id: int,
    data: Any = None,
    reason: str = "",
    guild_name: str = "",
    state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Envelope único de módulo: demo sempre falso, dado real ou null."""
    payload: dict[str, Any] = {
        "guild_id": str(guild_id),
        "module": module.to_dict(guild_id),
        "demo": False,
        "breadcrumb": breadcrumb(
            guild_id=guild_id, guild_name=guild_name, module=module
        ),
        "data": data,
    }
    if state is not None:
        payload["state"] = state
    if reason:
        payload["reason"] = reason
    return payload
