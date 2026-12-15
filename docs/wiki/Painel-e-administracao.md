# Painel e administração

O painel tem **duas visões**:

## Visão pública (usuários)

Login com Discord (SSO OAuth2, escopos `identify` + `guilds`). Cada
usuário vê e configura a Sophia **só nos servidores onde é dono/admin**
(e onde a Sophia está); servidor sem a Sophia mostra o link de convite.
Configuração por servidor: prefixo, mensagem de menção, toggles,
botões de cargo, painéis de cargos por reação e embeds de
boas-vindas/despedida com canal de destino.

Guia: [Painel de administração](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/admin-panel.md) ·
[SSO com Discord](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/sso-discord.md) ·
[Cargos por reação](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/reaction-roles.md) ·
[Entrada/saída de membros](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/member-events.md).

## Visão privada (time de desenvolvimento)

Área de administração do time, para gerenciar **quem pode fazer o quê**:

- **Login usuário/senha próprio de cada membro** (sem senha
  compartilhada; senha só como hash PBKDF2 com salt, bloqueio após
  tentativas) e/ou SSO Discord para IDs em `SOPHIA_ADMIN_USER_IDS`.
  Primeiro usuário é criado pela CLI `panel-admin create`.
- **RBAC:** usuário → perfil → permissões → funcionalidades
  (`dashboard.view`, `events.view`, `users.manage`). Perfis:
  `admin`, `operator`, `auditor`, `viewer` (catálogo completo no
  [modelo de dados](Banco-de-dados-MER.md)).
- **Dashboard de status:** painel, bot, bancos/backend, totais e visão
  geral de servidores/configurações.
- **Registro de eventos (auditoria):** tudo que acontece no painel —
  login/logout, mudanças de config, publicação de painéis, gestão de
  usuários, acessos negados, erros — sempre com **quem** fez e quando.

Guia completo: [Área de administração do time](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/admin-area.md).
Rotas e formatos: [API](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/api.md) · [OpenAPI](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/openapi.yaml).

## Limites atuais

- Sessões do painel ficam em memória de um processo (reiniciar pede
  login de novo) — item do caminho de escalabilidade X.
- Eventos do bot (comandos, reações) ainda não entram na auditoria;
  hoje ela cobre o painel.
