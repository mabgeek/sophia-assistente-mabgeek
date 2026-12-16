# Back-end para o front-end da Sophia (telas da Rebeca, PR nº 31)

Contrato entre o front-end TypeScript (Rebeca) e o back-end Python
(Dohko/Muse), integrado ao painel/API existentes em
`src/mabgeek_discord` — **sem API paralela** (`backend/panel_api.py` do
protótipo não vai para produção).

## Autenticação (SSO Discord)

- Botão **"Entrar com Discord"** navega para `GET /auth/discord/login`
  (mesma origem). O back-end redireciona ao Discord com `state`
  anti-CSRF e escopos **`identify guilds`** — nunca `bot`: convite do
  bot é outro fluxo (`invite_url` do bootstrap), separado do login.
  `identify` identifica o usuário; `guilds` é o que permite listar os
  servidores e aplicar o RBAC por `guild_id`. A configuração recusa
  qualquer outro escopo (`SsoConfig`).
- Callback `GET /auth/discord/callback` troca o `code` no back-end
  (Client Secret só no servidor), abre a sessão (cookie HttpOnly
  assinado) e volta para `/`. O front **nunca** cria sessão a partir de
  `?code=` nem guarda token no `localStorage`.
- Sem sessão, as rotas `/api/*` respondem `401`; o front mostra a tela
  pública e o botão de login. **Modo demonstração** é só do protótipo
  local e deve vir sinalizado na tela; em produção, `demo` é sempre
  `false` nas respostas.

## Bootstrap e CSRF

`GET /api/frontend/bootstrap` (autenticado) devolve: `demo: false`,
`user`, `csrf_token`, `auth` (URLs e escopos), `guilds` administráveis
(marcando `sophia_present`), `invite_url` e o catálogo `modules`
(id, label, `status`, endpoint-template). Toda escrita exige o cabeçalho
`X-CSRF-Token` com o `csrf_token` da sessão; `POST /auth/logout`
também.

## Módulos por guild_id

`GET /api/guilds/<guild_id>/modules/<modulo>` — RBAC do painel: só
dono/Administrador/Gerenciar servidor **e** Sophia presente no servidor
(senão `403`; módulo inexistente `404`). Envelope único:
`{guild_id, module, demo: false, data, reason?}`.

| Módulo | Status | `data` |
|---|---|---|
| `visao-geral` | implemented | guild, config real, totais de painéis/botões |
| `comunidade` | implemented | painéis de cargos por reação, button roles, endpoints de canais/cargos |
| `seguranca` | implemented | regra de acesso e exigência de CSRF |
| `engajamento` | implemented | boas-vindas/despedida reais da `GuildConfig` |
| `registros` | implemented | eventos de auditoria do guild (últimos 50) |
| `conta` | implemented | usuário da sessão + guild selecionado |
| `moderacao`, `suporte`, `conteudo`, `voz` | not_implemented | `null` + `reason` |
| `plano` | not_implemented | `subscription: null` + catálogo (R$ 29,90/mês; 12× R$ 25,90) |

Módulo sem back-end **não inventa dado**: `data: null` (ou assinatura
`null`) com `reason`. O front deve mostrar estado vazio/"em breve", não
métricas fictícias como reais.

## Escrita (já existente, reusar)

- `PUT /api/guilds/<id>/config` — config/boas-vindas (CSRF).
- `GET|POST|PUT|DELETE /api/guilds/<id>/reaction-roles[/<panel>]` e
  `POST .../publish` — cargos por reação (CSRF).
- `PUT /api/guilds/<id>/button-roles`, `GET .../channels|roles`.

Referência completa: [api.md](api.md) e [openapi.yaml](openapi.yaml).
