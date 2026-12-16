# API da Sophia — referência completa

Referência das interfaces públicas atuais da **Sophia — Assistente MabGeek**,
lida do código da branch `develop`:

1. **API HTTP do painel de administração e do SSO** (JSON + cookies);
2. **CLI** `python -m mabgeek_discord` (saída JSON);
3. **Comandos e interações do bot** no Discord (Gateway);
4. **Formatos JSON** persistidos/exportados (configuração por servidor,
   button roles, manifest do MVP, embeds, templates e agendamentos);
5. **Variáveis de ambiente** e **limites** validados no código;
6. **Teste de saúde/online** do bot (§9).

A especificação legível por máquina das rotas HTTP está em
[`openapi.yaml`](openapi.yaml) (OpenAPI 3.0.3). Guias de uso e operação:
[painel](admin-panel.md), [SSO](sso-discord.md), [bot online](bot-online.md),
[multi-servidor](multi-server.md), [MVP somente leitura](mvp-readonly.md),
[gerador de embeds](embed-generator.md), [guia da VM](vm-guide.md) e
[contrato do front-end](backend-frontend.md) (`GET /api/frontend/bootstrap`, `GET|PUT /api/frontend/state` e `GET /api/guilds/<id>/modules/<modulo>`), [especificação técnica/DAS](architecture.md) §5.2.

> **Escopo:** este documento descreve somente o que existe no código. Não há
> API pública com chave/Bearer própria da Sophia, webhooks de entrada,
> slash commands implementados nem rotas além das listadas aqui. O
> `invite-url` pede o escopo `applications.commands` para o futuro, mas
> nenhum comando de barra é registrado hoje.

## 1. Visão geral

| Superfície | Processo | Autenticação | Formato |
|---|---|---|---|
| Painel + SSO | `panel` (stdlib `http.server`) | OAuth2 do Discord → cookie de sessão da Sophia | HTML estático + JSON |
| CLI somente leitura/MVP | `guilds`, `channels`, `messages`, `download`, `sync` | `DISCORD_BOT_TOKEN` no ambiente | JSON em stdout |
| Bot online | `bot` (discord.py opcional) | token do bot + Gateway | mensagens/interações do Discord |
| Convite | `invite-url` | nenhuma (Client ID público) | JSON em stdout |
| Gerador de embeds | página estática `embed-generator/index.html` | URL de webhook digitada na página (não salva) | payload JSON do Discord |

Convenções:

- **IDs do Discord (snowflakes)** aparecem como **texto** nas respostas da
  API HTTP e da CLI de leitura (`id`, `guild_id` de canal, `role_id` de
  botão), porque não cabem com segurança num `number` de JavaScript.
  Exceções fiéis ao código: `GuildConfig.guild_id` é **número** (arquivo
  `guild_configs.json` e objeto `config` do painel) e, no arquivo
  `button_roles.json`, `role_id`/`guild_id` são números (ou `null`).
- **Erros da API HTTP** são sempre JSON: `{ "error": "<mensagem pt-BR>" }`.
- **Erros da CLI** são `{ "error": "<mensagem>" }` em **stderr**, código de
  saída `1` (erros de uso do `argparse` saem com código `2` e texto de ajuda).
- Barra final é ignorada no roteamento do painel (`/api/guilds/` equivale a
  `/api/guilds`); a raiz continua `/`.
- Nenhum segredo (token do bot, Client Secret, access token do usuário,
  URL de webhook) é devolvido por qualquer rota ou comando.

## 2. Autenticação, sessão e CSRF (painel/SSO)

### 2.1 Fluxo OAuth2

Escopos pedidos: `identify` + `guilds` (padrão; o painel força os dois
mesmo se `DISCORD_OAUTH_SCOPES` restringir). Nunca `bot` (convite é fluxo
separado) nem `email`; a configuração recusa escopo fora de
`identify`/`guilds` e a resposta de token também é conferida.

1. `GET /auth/discord/login` → `302` para
   `https://discord.com/oauth2/authorize` com `client_id`, `redirect_uri`,
   `response_type=code`, `scope` e `state` assinado (HMAC-SHA256); grava o
   cookie `sophia_oauth_state` (10 minutos).
2. O Discord autentica o usuário (tela oficial; a Sophia nunca pede
   usuário/senha) e redireciona para `DISCORD_REDIRECT_URI?code=…&state=…`,
   que deve ser a rota `GET /auth/discord/callback` deste painel e estar
   cadastrada, idêntica, em Developer Portal → OAuth2 → Redirects.
3. O callback valida `state` contra o cookie, troca o `code` no back-end
   (`POST https://discord.com/api/v10/oauth2/token`, com Client Secret),
   lê `GET /users/@me`, persiste a sessão no servidor (access/refresh
   token criptografados) e abre a validade rolante de 7 dias. Resposta:
   `302` para `/`, cookie `sophia_session` e limpeza do cookie de state.
4. `GET /api/me` devolve usuário, `csrf_token`, `session` e `invite_url`;
   `GET /api/frontend/bootstrap` restaura guilds, breadcrumb e estado.
5. `POST /auth/logout` (com CSRF, ver §2.3) revoga a sessão no servidor
   e limpa o cookie, sem apagar configurações nem estado do usuário.

### 2.2 Cookies e sessão

| Cookie | Conteúdo | Atributos | Validade |
|---|---|---|---|
| `sophia_oauth_state` | state anti-CSRF assinado | `Path=/; HttpOnly; SameSite=Lax` (+ `Secure` se habilitado) | 600 s |
| `sophia_session` | payload assinado HMAC-SHA256: usuário (`id`, `username`, `global_name`, `avatar`, `discriminator`), `iat`, `exp`, `sid` | idem | janela rolante `SOPHIA_SESSION_TTL_SECONDS` (padrão 604800 = 7 dias), renovado a cada uso válido |

- `Secure` vem ligado por padrão (`SOPHIA_COOKIE_SECURE=true`); desligar
  (`false`/`0`/`no`/`off`) só para `http://localhost`.
- **Access/refresh token do Discord não vão no cookie nem ao navegador**:
  ficam criptografados no registro autoritativo da sessão no servidor
  (`panel_sessions`, chave = hash do `session_id`). A validade da Sophia
  é rolante (7 dias por uso válido) e independente da expiração curta do
  access token: vencido, o back-end renova via refresh token sem novo
  login. Refresh revogado/expirado → sessão encerrada (`401`); falha
  transitória (429/5xx) → `502` preservando a sessão.
- **Reiniciar o painel não desloga**: `GET /auth/me` e as rotas `/api/*`
  exigem cookie válido **e** registro de sessão válido no servidor.
  Logout, novo login e expiração revogam o registro; trocar
  `SOPHIA_SESSION_SECRET` invalida cookies e tokens criptografados.
- **Estado/breadcrumb/preferências/favoritos** (`favorite_guild_ids`,
  até 100 servidores administrados) do usuário persistem no servidor
  (`panel_states`), separados da sessão, e são restaurados ao voltar —
  inclusive após expiração/logout e novo login. **Dado não salvo é
  perdido** ao perder a sessão: sem rascunho local recuperável; o front
  descarta a edição e recarrega do servidor (regra do Dohko).
- Autorização por servidor: o usuário precisa ser **dono** ou ter
  **Administrador** (bit `1<<3`) ou **Gerenciar servidor** (bit `1<<5`) no
  servidor (escopo `guilds`) **e** a Sophia precisa estar presente nele
  (cruzamento com os servidores do bot, somente leitura). Listas de
  servidores do usuário e do bot têm cache de 30 s no processo.

### 2.3 CSRF

Toda mutação com sessão válida exige o cabeçalho **`X-CSRF-Token`** com o
token devolvido por `GET /api/me`/bootstrap (derivado da sessão, comparação
em tempo constante): `PUT /api/frontend/state`,
`PUT /api/guilds/<id>/config`, `PUT /api/guilds/<id>/button-roles`,
`POST /auth/logout` e demais mutações. Ausente ou
inválido → `403`. Exceção fiel ao código: `POST /auth/logout` **sem**
sessão válida não exige CSRF; responde `200 {"ok": true}` e só limpa o
cookie.

### 2.4 Cabeçalhos de segurança

Todas as respostas do aplicativo levam `Content-Security-Policy`
(`default-src 'self'`, imagens só de `cdn.discordapp.com`,
`frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`,
`Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` e
`Cache-Control: no-store`. JSON usa
`Content-Type: application/json; charset=utf-8`.

## 3. Rotas HTTP

Base padrão: `http://127.0.0.1:8000` (`SOPHIA_PANEL_HOST`/`SOPHIA_PANEL_PORT`;
em produção, atrás de proxy reverso HTTPS). O servidor stdlib implementa
`GET`, `POST`, `PUT` e `DELETE`; outros métodos HTTP recebem `501` do
`http.server`. Método/caminho não reconhecidos pelo aplicativo → `404`.

Resumo:

| Método e caminho | Sessão | CSRF | Resposta de sucesso |
|---|---|---|---|
| `GET /` | não | — | `200` HTML do painel |
| `GET /static/app.js` | não | — | `200` JavaScript |
| `GET /static/styles.css` | não | — | `200` CSS |
| `GET /healthz` | não | — | `200 {"ok": true}` |
| `GET /metrics` | token opcional* | — | `200` texto Prometheus |
| `GET /auth/discord/login` | não | — | `302` → Discord + cookie de state |
| `GET /auth/discord/callback?code&state` | cookie de state | state | `302` → `/` + cookie de sessão |
| `GET /auth/me` | sessão persistente válida | — | `200 {"user": …, "session": …}` |
| `GET /api/me` | sessão do painel | — | `200 {user, csrf_token, session, invite_url}` |
| `GET /api/frontend/bootstrap` | sessão do painel | — | `200 {user, csrf_token, session, guilds, modules, breadcrumb, state, preferences, persistence}` |
| `GET /api/frontend/state` | sessão do painel | — | `200 {state, breadcrumb, preferences, persistence}` |
| `PUT /api/frontend/state` | sessão do painel | sim | `200 {state, breadcrumb, preferences, persistence}` |
| `GET /api/frontend/sessions` | sessão do painel | — | `200 {sessions, current, active_count, list_url, revoke_url_template, revoke_all_url}` |
| `DELETE /api/frontend/sessions/<id>` | sessão do painel (só as próprias) | sim | `200 {ok, revoked, current}` (`404` se não é do usuário) |
| `POST /api/frontend/sessions/revoke-all` | sessão do painel | sim | `200 {ok, revoked, kept_current, active, current_revoked}` (`keep_current` padrão `true`) |
| `GET /api/admin/sessions?user_id=` | `users.manage` | — | sessões ativas de um usuário Discord |
| `DELETE /api/admin/sessions/<id>?user_id=` / `POST /api/admin/sessions/revoke-all` | `users.manage` | sim | revoga sessão(ões) do usuário, com auditoria |
| `POST /auth/logout` | sessão do painel* | sim* | `200 {"ok": true}` |
| `GET /api/guilds` | sessão do painel | — | `200 {guilds, invite_url}` |
| `POST /api/admin/login` | usuário/senha próprios do time | — | `200 {username, profile, permissions, csrf_token}` + cookie admin |
| `GET /api/admin/me` | sessão admin ou SSO do time | — | `200 {username, actor_id, profile, permissions, csrf_token}` |
| `POST /api/admin/logout` | sessão admin | sim | `200 {"ok": true}` |
| `GET /api/admin/overview` | `dashboard.view` | — | `200 {services, totals, guilds, recent_events}` |
| `GET /api/admin/events?limit&action&guild_id` | `events.view` | — | `200 {events}` (auditoria) |
| `GET|POST /api/admin/users` | `users.manage` | POST: sim | lista/cria usuários (sem hash/senha) |
| `PUT|DELETE /api/admin/users/<usuario>` | `users.manage` | sim | senha/perfil/desativar/excluir |
| `GET|POST /api/admin/profiles` | `users.manage` | POST: sim | lista/cria perfis RBAC |
| `PUT|DELETE /api/admin/profiles/<codigo>` | `users.manage` | sim | edita/exclui perfil (código imutável) |
| `GET|POST /api/admin/permissions` | `users.manage` | POST: sim | lista/cria permissões RBAC |
| `PUT|DELETE /api/admin/permissions/<codigo>` | `users.manage` | sim | edita/exclui permissão |
| `GET|POST /api/admin/features` | `users.manage` | POST: sim | lista/cria funcionalidades |
| `PUT|DELETE /api/admin/features/<codigo>` | `users.manage` | sim | edita/exclui funcionalidade |
| `GET /api/guilds/<guild_id>` | sessão do painel | — | `200 {guild, config, button_role_bindings, presence, breadcrumb, state}` |
| `GET /api/guilds/<guild_id>/modules/<modulo>` | sessão do painel | — | `200 {guild_id, module, demo, breadcrumb, state, data, reason?}` |
| `PUT /api/guilds/<guild_id>/modules/<modulo>/config` | sessão do painel | sim | `200 {module_id, data}` (moderacao/suporte/conteudo/voz) |
| `POST /api/guilds/<guild_id>/modules/suporte/tickets` | sessão do painel | sim | `201 {ticket}` |
| `PUT /api/guilds/<guild_id>/modules/suporte/tickets/<ticket_id>` | sessão do painel | sim | `200 {ticket}` |
| `POST /api/guilds/<guild_id>/modules/conteudo/announcements` | sessão do painel | sim | `201 {announcement}` |
| `PUT|DELETE /api/guilds/<guild_id>/modules/conteudo/announcements/<id>` | sessão do painel | sim | `200 {announcement}` / `200 {ok}` |
| `POST /api/guilds/<guild_id>/modules/conteudo/announcements/<id>/approve` | sessão do painel | sim | `200 {announcement}` |
| `POST /api/guilds/<guild_id>/modules/conteudo/announcements/<id>/publish` | sessão do painel | sim | `200 {announcement}` (publica como a Sophia) |
| `POST /api/guilds/<guild_id>/modules/moderacao/cases` | sessão do painel | sim | `201 {case}` (warn/note/timeout/kick/ban) |
| `PUT /api/guilds/<guild_id>/config` | sessão do painel | sim | `200 {"config": …}` |
| `PUT /api/guilds/<guild_id>/button-roles` | sessão do painel | sim | `200 {"button_role_bindings": […]}` |
| `GET /api/guilds/<guild_id>/channels` | sessão do painel | — | `200 {"channels": […]}` |
| `GET /api/guilds/<guild_id>/roles` | sessão do painel | — | `200 {"roles": […]}` |
| `GET /api/guilds/<guild_id>/reaction-roles` | sessão do painel | — | `200 {"reaction_role_panels": […]}` |
| `POST /api/guilds/<guild_id>/reaction-roles` | sessão do painel | sim | `201 {"reaction_role_panel": …}` |
| `PUT /api/guilds/<guild_id>/reaction-roles/<panel_id>` | sessão do painel | sim | `200 {"reaction_role_panel": …}` |
| `DELETE /api/guilds/<guild_id>/reaction-roles/<panel_id>` | sessão do painel | sim | `200 {"ok": true}` |
| `POST /api/guilds/<guild_id>/reaction-roles/<panel_id>/publish` | sessão do painel | sim | `200 {"reaction_role_panel": …}` |

\* Ver exceção do logout sem sessão em §2.3.

Módulos `moderacao`/`suporte`/`conteudo`/`voz` têm back-end real
(configuração persistida por `guild_id`, tickets, anúncios e casos de
moderação; automod básico no bot; voz como configuração nesta etapa).
Contrato completo, campos de `settings` por módulo e limites:
[backend-frontend.md](backend-frontend.md) §"Módulos vendáveis".

### 3.1 Objetos reutilizados

**`user`** (SSO, escopo `identify`):

```json
{
  "id": "123456789012345678",
  "username": "dohko",
  "global_name": "Dohko",
  "display_name": "Dohko",
  "avatar_url": "https://cdn.discordapp.com/avatars/123456789012345678/abc.png"
}
```

`global_name` e `avatar_url` podem ser `null`; `display_name` é
`global_name` ou, na falta, `username`. O `discriminator` existe no cookie
de sessão, mas **não** é devolvido neste objeto.

**Servidor do painel** (item de `guilds` e campo `guild` do detalhe):

```json
{
  "id": "123456789012345678",
  "name": "MAB GEEK",
  "icon_url": "https://cdn.discordapp.com/icons/123456789012345678/abc.png",
  "owner": true,
  "permissions": "8",
  "can_manage": true,
  "sophia_present": true,
  "config": { "guild_id": 123456789012345678, "…": "ver §6.1" }
}
```

`icon_url` pode ser `null`; `permissions` é o bitfield do usuário como
**texto**; `can_manage` já vem filtrado (só administráveis são listados);
`config` é `null` quando a Sophia não está no servidor. Listar servidores
**cria/reativa** a configuração dos servidores onde a Sophia está presente
(padrões seguros, §6.1) — efeito colateral intencional da leitura.

**`config`** e **botão de cargo**: ver §6.1 e §6.2. Na API, o botão vem
como `{custom_id, slug, role_id (texto), label, guild_id (texto|null)}`.

### 3.2 `GET /`, `GET /static/app.js`, `GET /static/styles.css`

Telas pt-BR sem build (login, servidores, configuração). Sem autenticação;
o front-end chama `/api/me` e mostra o login quando recebe `401`.

### 3.3 `GET /healthz`

`200 {"ok": true}`. Não verifica Discord, disco nem sessão — só que o
processo responde.

### 3.3.1 `GET /metrics`

Métricas em formato de exposição Prometheus (`text/plain; version=0.0.4`),
só com a stdlib: `sophia_panel_up`, `sophia_panel_uptime_seconds`,
`sophia_http_requests_total{method,route,status}` (rota normalizada, IDs
viram `{id}`) e `sophia_http_request_duration_seconds` (sum/count).
`/metrics` e `/healthz` não se contam. Sem `SOPHIA_METRICS_TOKEN` no
ambiente, responde sem autenticação (só rede interna); com o token definido,
exige `Authorization: Bearer <token>` e responde `401` sem ele. Stack de
coleta/alertas: [monitoring.md](monitoring.md).

### 3.4 `GET /auth/discord/login`

`302` com `Location` para a URL de autorização do Discord e
`Set-Cookie: sophia_oauth_state=…`. A URL não contém segredo.

### 3.5 `GET /auth/discord/callback`

Parâmetros de query: `code` e `state` (do Discord); cookie
`sophia_oauth_state` obrigatório.

- Sucesso: `302` para `/`, `Set-Cookie: sophia_session=…` e limpeza do
  cookie de state.
- `400 {"error": …}`: sem `code`, `state` ausente/divergente/assinatura
  inválida, ou resposta OAuth inválida do Discord (JSON inesperado, sem
  `access_token`). Limpa o cookie de state.
- `502 {"error": "O Discord não respondeu como esperado. Tente de novo."}`:
  erro HTTP do Discord na troca do code ou na leitura do usuário (o corpo
  da API do Discord não é vazado).

### 3.6 `GET /auth/me`

Valida só o cookie assinado (não exige sessão server-side do painel).

- `200 {"user": {…}}`
- `401 {"error": "Não autenticado."}` — cookie ausente, adulterado ou expirado.

### 3.7 `GET /api/me`

Exige sessão do painel (cookie + estado server-side).

```json
{
  "user": { "id": "…", "username": "…", "global_name": null,
            "display_name": "…", "avatar_url": null },
  "csrf_token": "<token da sessão>",
  "is_admin": false,
  "invite_url": "https://discord.com/oauth2/authorize?client_id=…&permissions=2416012352&scope=bot%20applications.commands"
}
```

- `401 {"error": "Faça login com o Discord para continuar."}` — cookie
  ausente/adulterado/expirado.
- `401 {"error": "Sessão encerrada. Faça login com o Discord de novo."}` —
  cookie válido, mas sem sessão server-side (logout, reinício do painel ou
  access token expirado).

### 3.8 `POST /auth/logout`

Sem corpo. Com sessão válida exige `X-CSRF-Token` (senão `403`); apaga a
sessão server-side e limpa o cookie. Sem sessão válida, `200` direto
limpando o cookie (ver §2.3). Sucesso: `200 {"ok": true}`.

### 3.8b Área do time: `GET /api/admin/overview` e `GET /api/admin/events`

Visão privada da MabGeek ([admin-area.md](admin-area.md)): login
**usuário/senha próprios** de cada membro (`POST /api/admin/login`,
hash PBKDF2, bloqueio após 5 falhas → `429`) ou SSO Discord de ID em
`SOPHIA_ADMIN_USER_IDS` (perfil `admin`). RBAC por funcionalidade:
`dashboard.view` (overview), `events.view` (events), `users.manage`
(users); perfis `admin`/`operator`/`auditor`/`viewer`. Sem permissão →
`403` (evento `admin.permission_denied`), sem login → `401`. `overview` traz status de painel/bot (sonda REST)/bancos, totais,
servidores/configurações e os 20 eventos recentes. `events` lista a
auditoria (login/logout, mudanças de config/botões/painéis, publicação,
acesso negado, erros 5xx) com filtros `limit` (1–500), `action` e
`guild_id`; `limit` não numérico → `400`.

### 3.9 `GET /api/guilds`

Servidores onde o usuário é dono/Administrador/Gerenciar servidor,
ordenados com a Sophia presente primeiro e depois por nome
(case-insensitive):

```json
{ "guilds": [ { "…servidor do painel…" } ], "invite_url": "https://…" }
```

Erros: `401` (sessão), `502` (Discord não respondeu ao listar servidores
do usuário ou do bot).

### 3.10 `GET /api/guilds/<guild_id>`

`<guild_id>` numérico positivo; inválido → `400 {"error": "Servidor inválido."}`
(a validação do ID acontece **antes** da checagem de sessão).

```json
{
  "guild": { "…servidor do painel, sophia_present=true, config preenchida…" },
  "config": { "…§6.1…" },
  "button_role_bindings": [ { "custom_id": "sophia:role:gamer", "slug": "gamer",
                              "role_id": "…", "label": "Gamer", "guild_id": "…" } ],
  "reaction_role_panels": [ { "…painel de cargos por reação, §3.14…" } ],
  "presence": "MabGeek | !help"
}
```

`button_role_bindings` inclui os botões deste servidor **e** os legados sem
servidor (`guild_id: null`). `presence` é a presença **global** do bot
(`SOPHIA_BOT_PRESENCE`), somente leitura — não existe presença por servidor.

Erros: `400` ID inválido; `401` sessão; `403` usuário sem
Administrador/Gerenciar servidor neste servidor (ou servidor fora da conta)
ou Sophia ausente nele; `502` Discord.

### 3.11 `PUT /api/guilds/<guild_id>/config`

Cabeçalhos: cookie de sessão, `X-CSRF-Token`, corpo JSON (máx. 64 KiB).
Ordem das checagens: ID (`400`) → sessão (`401`) → CSRF (`403`) → tamanho
(`413`) → JSON (`400`) → validação dos campos (`400`) → autorização no
servidor (`403`) → gravação.

Corpo: objeto com **ao menos um** campo editável; campo desconhecido →
`400`. Campos:

| Campo | Tipo | Regra |
|---|---|---|
| `prefix` | texto | 1–3 caracteres, sem espaço (espaços nas pontas são removidos) |
| `mention_message` | texto | até 500 caracteres; pontas removidas; vazio = ajuda padrão |
| `commands_enabled` | booleano | liga/desliga `!ping`/`!status`/`!help` neste servidor |
| `mention_reply_enabled` | booleano | responde ou não a menções |
| `button_roles_enabled` | booleano | botões de cargo funcionam ou não |
| `reaction_roles_enabled` | booleano | cargos por reação funcionam ou não |
| `welcome_enabled` / `farewell_enabled` | booleano | liga/desliga o embed de boas-vindas/despedida |
| `welcome_channel_id` / `farewell_channel_id` | texto (snowflake) ou `null` | **canal de destino de cada embed**; `null` = não postar |
| `welcome_title` / `farewell_title` | texto ≤ 256 | título do embed, com variáveis `{usuario}`/`{nome}`/`{servidor}`/`{membros}` |
| `welcome_description` / `farewell_description` | texto ≤ 2000 | descrição do embed, mesmas variáveis |
| `welcome_color` / `farewell_color` | inteiro 0–16777215 ou `"#RRGGBB"` | cor do embed |
| `welcome_image_url` / `farewell_image_url` | texto | URL http(s) da imagem do embed ou vazio |

Booleanos precisam ser `true`/`false` JSON (não `0`/`1`/texto). Sucesso:
`200 {"config": {…config completa atualizada…}}`. A gravação vai para o
backend de persistência compartilhado com o bot (JSON/MongoDB/relacional,
[database.md](database.md)), que relê a config a cada uso — vale sem
reiniciar o bot. Guia dos eventos: [member-events.md](member-events.md).

### 3.12 `PUT /api/guilds/<guild_id>/button-roles`

Mesmos cabeçalhos e ordem de checagens do §3.11. Substitui a **lista
completa** de botões deste servidor (lista vazia apaga os dele; botões de
outros servidores não são tocados; botões legados sem servidor que não
voltarem na lista são removidos, e os que voltarem são adotados por este
servidor).

```json
{
  "bindings": [
    { "slug": "gamer", "role_id": "123456789012345678", "label": "Gamer" },
    { "custom_id": "sophia:role:eventos", "role_id": 123456789012345679, "label": "Eventos" }
  ]
}
```

Regras (`400` quando violadas):

- corpo precisa ser `{"bindings": [...]}`; no máximo **100** botões;
- cada item é objeto com `slug` **ou** `custom_id` completo
  (`sophia:role:<slug>`); slug: `^[a-z0-9][a-z0-9_-]{0,63}$`;
- `custom_id` duplicado na lista → erro; slug já usado em **outro**
  servidor → `400` (o `custom_id` é único globalmente);
- `role_id` numérico positivo, como texto ou número;
- `label` opcional, até 80 caracteres.

Sucesso: `200 {"button_role_bindings": […]}` com a lista resultante do
servidor (incluindo legados restantes, se houver), no formato da API
(`role_id`/`guild_id` como texto).

### 3.13 `GET /api/guilds/<guild_id>/channels` e `.../roles`

Somente leitura, para a GUI montar os seletores de cargos por reação.
Exigem sessão e a mesma autorização do §3.10 (admin/gerenciar servidor +
Sophia presente); dados vêm da API REST do Discord com o token do bot, só
no back-end.

- `channels`: canais de texto (`type 0`) e anúncios (`type 5`), ordenados
  por nome: `{"channels": [{"id": "…", "name": "cargos", "type": 0}]}`.
- `roles`: cargos do servidor sem o `@everyone`, do maior para o menor na
  hierarquia: `{"roles": [{"id": "…", "name": "Gamer", "position": 3,
  "color": 0, "managed": false}]}`. Cargos `managed` (de integrações/bots)
  não devem ser usados em painéis: o Discord não deixa atribuí-los à mão.

### 3.14 Cargos por reação — CRUD de painéis

Guia de uso e modos: `docs/reaction-roles.md`. Objeto painel (IDs como
texto; `id` é interno da Sophia, 12 hex):

```json
{
  "id": "a1b2c3d4e5f6",
  "guild_id": "123456789012345678",
  "channel_id": "234567890123456789",
  "message_id": null,
  "title": "Escolha sua cor",
  "description": "Reaja abaixo",
  "mode": "unique",
  "pairs": [
    { "emoji": "🔴", "emoji_key": "🔴", "emoji_name": "🔴",
      "emoji_id": null, "animated": false,
      "role_id": "345678901234567890", "label": "Vermelho" },
    { "emoji": "<:azul:123456789012345678>",
      "emoji_key": "azul:123456789012345678", "emoji_name": "azul",
      "emoji_id": "123456789012345678", "animated": false,
      "role_id": "456789012345678901", "label": "Azul" }
  ]
}
```

- `GET .../reaction-roles` → `200 {"reaction_role_panels": […]}` (só os
  deste servidor).
- `POST .../reaction-roles` (CSRF) cria → `201 {"reaction_role_panel": …}`.
- `PUT .../reaction-roles/<panel_id>` (CSRF) substitui → `200`.
- `DELETE .../reaction-roles/<panel_id>` (CSRF) exclui o cadastro →
  `200 {"ok": true}`; a mensagem no Discord **não** é apagada.
- Painel inexistente ou de outro servidor → `404`.

Corpo de criação/edição: `{channel_id, message_id?, title?, description?,
mode, pairs}`. Regras (`400` quando violadas): campo desconhecido;
`channel_id`/`message_id`/`role_id` numéricos positivos (texto ou número);
`message_id` ausente/vazio/`null` = publicar embed novo depois; `title`
≤ 256 (padrão `Cargos por reação`); `description` ≤ 2000; `mode` um de
`normal|unique|binding|verify|drop|reversed` (padrão `normal`); `pairs`
de 1 a **20** (limite de reações por mensagem), cada um
`{emoji, role_id, label?}` com `label` ≤ 80; emoji Unicode ou customizado
`<:nome:id>`/`<a:nome:id>`/`nome:id`; emoji duplicado no painel é erro.
Ordem das checagens: ID do servidor (`400`) → sessão (`401`) → CSRF
(`403`, nas mutações) → tamanho/JSON (`413`/`400`) → validação (`400`) →
autorização no servidor (`403`) → existência do painel (`404`, PUT/DELETE).

### 3.15 `POST /api/guilds/<guild_id>/reaction-roles/<panel_id>/publish`

Publica o painel no Discord usando o token do bot no back-end (CSRF;
corpo ignorado, envie `{}`):

- sem `message_id`: posta um embed novo no `channel_id` (título, descrição
  e linhas `emoji <@&cargo> — rótulo`), grava o `message_id` retornado;
- com `message_id`: valida que a mensagem existe naquele canal;
- nos dois casos adiciona as reações dos pares, na ordem, como a Sophia.

Sucesso: `200 {"reaction_role_panel": …}` já com `message_id`. Falha do
Discord (sem permissão no canal, canal/mensagem apagados, emoji sem
acesso) → `502` genérico, sem vazar corpo da API. Republicar é seguro:
recoloca as reações que faltarem. Pré-requisitos no servidor (cargos
existentes, *Gerenciar cargos*, cargo da Sophia acima dos atribuídos):
`docs/reaction-roles.md`.

### 3.16 Erros HTTP — tabela geral

| Status | Quando | Corpo |
|---|---|---|
| `400` | ID de servidor inválido; JSON inválido; validação de config/botões/painéis de reação; callback OAuth inválido | `{"error": "<motivo pt-BR>"}` |
| `401` | sem sessão, cookie inválido/expirado, sessão server-side encerrada | `{"error": …}` |
| `403` | CSRF ausente/inválido; sem permissão no servidor; Sophia ausente no servidor | `{"error": …}` |
| `404` | rota/método não reconhecidos; painel de reação inexistente/de outro servidor | `{"error": …}` |
| `413` | corpo > 64 KiB (65536 bytes) nas rotas com corpo JSON | `{"error": "Corpo da requisição muito grande."}` |
| `500` | falha interna inesperada (sem detalhe) | `{"error": "Erro interno do painel."}` |
| `501` | método HTTP não implementado pelo servidor stdlib (ex.: `HEAD`, `OPTIONS`) | HTML do `http.server` |
| `502` | erro HTTP/resposta inesperada da API do Discord | `{"error": "O Discord não respondeu como esperado. Tente de novo."}` |

Não há rate limiting próprio, paginação nem versionamento de rota
(`/v1/…`) hoje.

## 4. CLI

Invocação: `python -m mabgeek_discord <comando> [opções]` (ou os scripts
instalados `sophia-assistente-mabgeek` / `mabgeek-discord`). Sem instalar o
pacote, rode da raiz do repositório com `PYTHONPATH=src`. Saída de sucesso:
JSON indentado em stdout, código `0`, salvo comandos bloqueantes (`bot`,
`panel` sem `--check`). Erro tratado: `{"error": "…"}` em stderr, código
`1`. `--help` existe na raiz e em cada subcomando (código `0`).

| Comando | Argumentos/opções | Token? | Saída |
|---|---|---|---|
| `guilds` | — | bot | lista de servidores do bot |
| `channels <guild_id>` | posicional | bot | lista de canais do servidor |
| `messages <channel_id>` | `--limit N` (padrão 50) | bot | mensagens recentes |
| `download <channel_id> <dest>` | `--limit N` (padrão 50) | bot | caminhos baixados |
| `sync` | `--dest`, `--guild-id`, `--channel-id` (repetível), `--limit`, `--dropbox`, `--dropbox-root` | bot (+Dropbox se `--dropbox`) | manifest |
| `bot` | `--check` | bot | bloqueante; com `--check`, resumo JSON |
| `invite-url` | `--client-id` | não | link de convite + permissões |
| `panel` | `--host`, `--port`, `--check` | painel/SSO | bloqueante; com `--check`, resumo JSON |

Leitura do Discord usa a API REST oficial v10
(`https://discord.com/api/v10`), `Authorization: Bot <token>`, timeout de
30 s por requisição. Erro HTTP do Discord vira
`{"error": "Discord API respondeu <status>: <corpo até 300 caracteres>"}`
em stderr, código `1`. O token **nunca** é enviado à CDN ao baixar anexos.

### 4.1 `guilds`

```json
[ { "id": "123456789012345678", "name": "MAB GEEK" } ]
```

### 4.2 `channels <guild_id>`

Todos os canais do servidor (sem filtro de tipo neste comando):

```json
[ { "id": "…", "name": "geral", "type": 0, "guild_id": "…" } ]
```

`type` segue a numeração oficial do Discord (0 texto, 5 anúncios, etc.);
`guild_id` pode ser `null` se a API não devolver.

### 4.3 `messages <channel_id> [--limit N]`

`--limit` é limitado ao intervalo **1–100** (valores fora são ajustados,
não geram erro). Ordem: a devolvida pela API do Discord (recentes primeiro).

```json
[
  {
    "id": "…", "channel_id": "…", "author": "username",
    "content": "texto", "timestamp": "2026-12-14T23:00:00.000000+00:00",
    "attachments": [
      { "id": "…", "filename": "roteiro.pdf", "url": "https://cdn.discordapp.com/…",
        "size": 12345, "content_type": "application/pdf" }
    ]
  }
]
```

`author` é só o `username`; `content_type` pode ser `null`. Sem a intent
de leitura/conteúdo conforme o caso, o Discord pode devolver `content`
vazio — a CLI apenas repassa o que a API entrega.

### 4.4 `download <channel_id> <dest> [--limit N]`

Baixa os anexos das mensagens recentes para a pasta `dest` (criada se não
existir). Nome sanitizado (`[^A-Za-z0-9._-]` → `_`, sem diretórios); em
colisão de nome, grava `<nome>-<attachment_id>.<ext>`. Não deduplica entre
execuções (para isso, `sync`).

```json
{ "downloaded": ["dest/roteiro.pdf", "dest/pauta-123456789012345678.pdf"] }
```

### 4.5 `sync` (MVP somente leitura)

Opções: `--dest <pasta>` (padrão `sophia-arquivo`; pode ser a pasta
sincronizada do Dropbox), `--guild-id <id>` (só este servidor),
`--channel-id <id>` repetível (só estes canais), `--limit N` (padrão 50,
ajustado a 1–100 por canal), `--dropbox` (envia direto à API do Dropbox,
exige `DROPBOX_ACCESS_TOKEN`; `--dest` é ignorado), `--dropbox-root
<caminho>` (padrão `/Sophia`).

Comportamento:

- Percorre servidores do bot → canais de **texto (0) e anúncios (5)** →
  mensagens recentes → anexos ainda não conhecidos.
- Grava `servidor/canal/mensagens.json` (índice: `id`, `author`, `content`,
  `timestamp`, `attachments` só com nomes de arquivo) e cada anexo em
  `servidor/canal/AAAA-MM-DD/<attachment_id>-<arquivo>` (nomes de
  servidor/canal em slug minúsculo sem acento; data do timestamp da
  mensagem, ou `sem-data`).
- Atualiza `manifest.json` na raiz do destino (§6.3), preservando entradas
  anteriores e deduplicando por `attachment_id` — rodar de novo não baixa
  o que já está no manifest, mesmo com filtros diferentes.
- No Dropbox: upload com `mode: overwrite` em
  `<dropbox-root>/<caminho relativo>`; manifest anterior é lido de volta
  (falha na leitura = começa do zero).

Saída: o manifest completo em JSON (§6.3).

### 4.6 `bot [--check]`

Sem `--check`: sobe o processo persistente do Gateway (discord.py,
dependência opcional `pip install ".[bot]"`), bloqueante até Ctrl+C/parada
do serviço. Sem discord.py instalado:
`{"error": "discord.py não instalado. Rode: pip install '.[bot]'"}` em
stderr, código `1`.

Com `--check`: valida a configuração sem conectar e imprime:

```json
{
  "bot": "config-ok",
  "discord_py_installed": true,
  "prefix": "!",
  "presence": "MabGeek | !help",
  "message_content_intent": true,
  "members_intent": true,
  "button_roles_file": "button_roles.json",
  "guild_configs_file": "guild_configs.json",
  "storage_backend": "json",
  "mongodb_configured": false,
  "database_configured": false,
  "token_defined": true
}
```

Código `0` se discord.py estiver instalado; `1` se não estiver (o JSON
ainda sai em stdout). Token ausente/prefixo inválido: `{"error": …}` em
stderr, código `1`, sem imprimir o resumo.

### 4.7 `invite-url [--client-id <id>]`

Sem token. Client ID vem de `--client-id` ou `DISCORD_CLIENT_ID`; precisa
ser numérico com 17–20 dígitos, senão erro em stderr, código `1`.

```json
{
  "invite_url": "https://discord.com/oauth2/authorize?client_id=…&permissions=2416012352&scope=bot%20applications.commands",
  "client_id": "…",
  "scopes": ["bot", "applications.commands"],
  "permissions": 2416012352,
  "permission_names": ["add_reactions", "view_channel", "send_messages",
                       "manage_messages", "embed_links",
                       "read_message_history", "manage_roles",
                       "use_application_commands"],
  "permissions_detail": [
    { "name": "view_channel", "reason": "enxergar os canais onde a Sophia vai atuar" }
  ],
  "note": "Para funcionar em servidores de outras pessoas, ligue Public Bot no Developer Portal (Bot → Public Bot). Ver docs/multi-server.md."
}
```

Permissões mínimas, **nunca** `Administrator`. Para o convite funcionar
fora da conta dona, o bot precisa estar público no Developer Portal.

### 4.8 `panel [--host <host>] [--port <porta>] [--check]`

Sem `--check`: sobe o painel HTTP (§3), bloqueante. `--host`/`--port`
sobrescrevem `SOPHIA_PANEL_HOST`/`SOPHIA_PANEL_PORT` (valores vazios/zero
são ignorados e vale o ambiente/padrão). Porta fora de 1–65535 ou não
numérica → erro, código `1`.

Com `--check`: valida a configuração sem subir o servidor:

```json
{
  "panel": "config-ok",
  "host": "127.0.0.1", "port": 8000,
  "scopes": ["identify", "guilds"],
  "redirect_uri": "http://localhost:8000/auth/discord/callback",
  "cookie_secure": true,
  "guild_configs_file": "guild_configs.json",
  "button_roles_file": "button_roles.json",
  "presence": "MabGeek | !help",
  "storage_backend": "json",
  "mongodb_configured": false,
  "database_configured": false,
  "bot_token_defined": true,
  "client_secret_defined": true
}
```

Segredos nunca aparecem — só os booleanos `*_defined`.

## 5. Bot no Discord (Gateway)

Processo do comando `bot`. Intents: `guilds` + `guild_messages` +
`guild_reactions` (cargos por reação) e as privilegiadas `message_content`
(`SOPHIA_BOT_MESSAGE_CONTENT`, padrão ligada) e `guild_members`
(`SOPHIA_BOT_MEMBERS`, padrão ligada; entrada/saída de membros) — ambas
precisam estar ativadas no Developer Portal. Se a intent de membros
estiver desligada lá, o bot sobe sem ela (log de aviso), sem quebrar. Presença: online, atividade `SOPHIA_BOT_PRESENCE`
(padrão `MabGeek | !help`), igual em todos os servidores.

Comandos de prefixo (prefixo global `SOPHIA_BOT_PREFIX`, padrão `!`, ou o
prefixo do servidor, §6.1; menção antes do comando é ignorada na leitura):

| Comando | Resposta |
|---|---|
| `<prefixo>ping` | `🏓 Pong!` (+ `Latência: N ms.` quando conhecida) |
| `<prefixo>status` | `✅ Sophia online e conectada ao Gateway do Discord. Servidores: N. Latência: N ms.` (contadores só quando conhecidos) |
| `<prefixo>help` ou `<prefixo>ajuda` | ajuda pt-BR com os comandos do prefixo vigente |
| `<prefixo>embed Título \| Descrição \| cor: #5865F2 \| imagem: URL \| rodapé: texto \| campo: Nome=Valor` | publica **embed único** no canal (título, descrição, campos, imagem, rodapé/imagem do rodapé e cor); só quem pode **gerenciar mensagens ou o servidor** |
| `/embed` (slash) | mesmo embed único, com parâmetros `titulo`, `descricao`, `cor`, `imagem`, `rodape`, `imagem_rodape`; mesma permissão |

Regras:

- Nunca responde a mensagens de outros bots.
- Menção à Sophia sem comando (**anti-spam, Sr. Cléo 2026-12-16**): em
  servidor, só responde no canal configurado em `mention_channel_id`
  (via `PUT /api/guilds/<id>/config`); sem canal configurado ou em outro
  canal, silêncio — nada de ajuda a cada menção. No canal certo responde
  `mention_message`, se configurada; senão, a ajuda. Desligável também
  por `mention_reply_enabled`. Ajuda completa (`!help`/`/help`) só no
  canal de comandos (`mention_channel_id`); fora dele, resposta curta
  apontando o canal — e tudo com **cooldown de 30s por canal**.
- Em DM vale o prefixo/comportamento global (sem config de servidor);
  `embed` em DM é recusado (só dentro de servidor).
- **Toggle por comando:** `GET|PUT /api/guilds/<id>/commands` (PUT com
  CSRF + RBAC) lista o catálogo real com `enabled` por comando e grava
  `disabled_commands` na config do servidor; o bot silencia comando
  desligado naquele `guild_id` (prefixo e slash). Contrato do front em
  [backend-frontend.md](backend-frontend.md).
- Sem `message_content`, comandos de prefixo em servidor não são lidos;
  menções e botões continuam funcionando.
- **Button roles:** clique em botão com `custom_id` `sophia:role:<slug>`
  alterna (toggle) o cargo associado (§6.2) e responde de forma efêmera
  `✅ Cargo <@&id> adicionado!` / `✅ Cargo <@&id> removido.`. Botão sem
  cargo associado, cargo apagado ou falta de permissão/hierarquia geram
  resposta efêmera amigável; botão de outro servidor, `custom_id` que não
  é de cargo, clique fora de servidor ou servidor com
  `button_roles_enabled=false`: silêncio. Menus de seleção ainda **não**
  têm handler no bot.
- **Cargos por reação:** eventos raw de reação adicionada/removida
  (`on_raw_reaction_add/remove`) em mensagem de painel (§6.7) dão/removem
  cargos conforme o modo (`normal`, `unique`, `binding`, `verify`, `drop`,
  `reversed` — tabela em `docs/reaction-roles.md`). Reações de bots são
  ignoradas; servidor com `reaction_roles_enabled=false`: silêncio. Sem
  *Gerenciar cargos* ou com o cargo da Sophia abaixo do cargo do painel, o
  Discord recusa e o bot só registra aviso no log. Nos modos que removem a
  reação do membro (`verify`/`drop`/`binding` recusado) é preciso também
  *Gerenciar mensagens* no canal.
- **Entrada/saída de membros:** `on_member_join`/`on_member_remove` postam
  o embed de boas-vindas/despedida no canal configurado por servidor
  (`welcome_channel_id`/`farewell_channel_id`, §6.1), com variáveis
  `{usuario}`/`{nome}`/`{servidor}`/`{membros}` e foto do membro como
  miniatura. Toggle desligado, sem canal ou evento de bot: silêncio.
  Guia: [member-events.md](member-events.md).
- Ao entrar num servidor, cria a configuração com padrões seguros; ao
  sair, marca `active=false` sem apagar; ao voltar, reativa mantendo as
  preferências. Na inicialização, sincroniza a config dos servidores já
  conhecidos (idempotente).

## 6. Formatos JSON

### 6.1 Configuração por servidor — `guild_configs.json` / banco

Compartilhada por bot e painel no backend de persistência escolhido
(JSON fallback, MongoDB ou relacional — [database.md](database.md)). No
JSON (caminho: `SOPHIA_GUILD_CONFIGS_FILE`, padrão `guild_configs.json`,
fora do Git): objeto indexado pelo `guild_id` como texto; escrita
atômica; repositories relêem o disco a cada operação. No MongoDB é a
coleção `guild_configs` e no relacional a tabela homônima, com os mesmos
campos.

```json
{
  "123456789012345678": {
    "guild_id": 123456789012345678,
    "guild_name": "MAB GEEK",
    "prefix": "!",
    "commands_enabled": true,
    "mention_reply_enabled": true,
    "button_roles_enabled": true,
    "reaction_roles_enabled": true,
    "welcome_enabled": false,
    "mention_message": "",
    "welcome_channel_id": null,
    "welcome_title": "Bem-vindo(a), {usuario}! 👋",
    "welcome_description": "{usuario} entrou no servidor **{servidor}**. Seja bem-vindo(a)!",
    "welcome_color": 3066993,
    "welcome_image_url": "",
    "farewell_enabled": false,
    "farewell_channel_id": null,
    "farewell_title": "Até logo, {usuario} 👋",
    "farewell_description": "{usuario} saiu do servidor **{servidor}**.",
    "farewell_color": 15158332,
    "farewell_image_url": "",
    "active": true
  }
}
```

| Campo | Tipo | Padrão (servidor novo) | Editável no painel |
|---|---|---|---|
| `guild_id` | número > 0 | — | não |
| `guild_name` | texto | nome conhecido ou `""` | não (atualizado pelo bot/painel) |
| `prefix` | texto 1–3, sem espaço | prefixo global | sim |
| `commands_enabled` | booleano | `true` | sim |
| `mention_reply_enabled` | booleano | `true` | sim |
| `button_roles_enabled` | booleano | `true` | sim |
| `reaction_roles_enabled` | booleano | `true` | sim |
| `welcome_enabled` / `farewell_enabled` | booleano | `false` | sim |
| `welcome_channel_id` / `farewell_channel_id` | número ou `null` | `null` | sim (ID como texto na API) |
| `welcome_title` / `farewell_title` | texto ≤ 256 | padrões pt-BR com `{usuario}` | sim |
| `welcome_description` / `farewell_description` | texto ≤ 2000 | padrões pt-BR | sim |
| `welcome_color` / `farewell_color` | inteiro 0–16777215 | verde / vermelho | sim (inteiro ou `#RRGGBB` na API) |
| `welcome_image_url` / `farewell_image_url` | texto | `""` | sim |
| `mention_message` | texto ≤ 500 | `""` | sim |
| `active` | booleano | `true` | não (entrada/saída do bot) |

Arquivo ausente/vazio = nenhuma config; JSON inválido ou não-objeto =
erro ao carregar. Campos ausentes num item assumem os padrões acima.

### 6.2 Button roles — `button_roles.json`

Arquivo compartilhado por bot, painel e gerador de embeds (caminho:
`SOPHIA_BUTTON_ROLES_FILE`, padrão `button_roles.json`). **Lista** JSON;
escrita atômica; relido a cada operação.

```json
[
  {
    "custom_id": "sophia:role:gamer",
    "role_id": 123456789012345678,
    "label": "Gamer",
    "guild_id": 123456789012345679
  },
  { "custom_id": "sophia:role:eventos", "role_id": 123456789012345680,
    "label": "Eventos", "guild_id": null }
]
```

- `custom_id`: `sophia:role:<slug>`, slug `^[a-z0-9][a-z0-9_-]{0,63}$`,
  único no arquivo inteiro (não é por servidor).
- `role_id`: número > 0 (no arquivo); `label`: texto (padrão `""`);
  `guild_id`: número > 0 ou `null` (legado/global, anterior ao painel).
- Semente opcional por ambiente: `SOPHIA_BUTTON_ROLE_BINDINGS` com o mesmo
  JSON (lista); ao subir o bot, cada item é gravado/atualizado no arquivo.
- Na API do painel o mesmo botão aparece com `slug` extra e
  `role_id`/`guild_id` como **texto** (§3.10).

### 6.3 Manifest do MVP — `manifest.json`

Gerado pelo `sync` na raiz do destino (local ou Dropbox) e impresso em
stdout:

```json
{
  "generated_at": "2026-12-14T23:00:00+00:00",
  "total": 1,
  "entries": [
    {
      "guild_id": "…", "guild_name": "MAB GEEK",
      "channel_id": "…", "channel_name": "geral",
      "message_id": "…", "attachment_id": "…",
      "filename": "roteiro.pdf",
      "path": "mab-geek/geral/2026-12-14/<attachment_id>-roteiro.pdf",
      "size": 12345, "sha256": "<hex sha256 do arquivo>",
      "timestamp": "2026-12-14T22:00:00.000000+00:00",
      "author": "username"
    }
  ]
}
```

`generated_at` em UTC (ISO 8601); `total` = nº de entradas (inclui as de
execuções anteriores preservadas). Índice por canal
(`servidor/canal/mensagens.json`): lista de
`{id, author, content, timestamp, attachments: [<nomes de arquivo>]}` das
mensagens lidas naquela execução, sobrescrito a cada `sync`.

### 6.4 Payload de embed/componentes (gerador e webhook)

O gerador (`embed-generator/index.html`) monta o payload oficial de
mensagem do Discord e pode enviá-lo por `POST` JSON à URL de webhook
digitada (com `?wait=true`), sem salvar a URL. Formas geradas:

**Mensagem clássica** — campos opcionais omitidos quando vazios; no
máximo **1 embed**:

```json
{
  "username": "Sophia | MabGeek",
  "avatar_url": "https://…",
  "content": "texto acima do embed",
  "embeds": [
    {
      "title": "…", "url": "https://…", "description": "…", "color": 8150271,
      "author": { "name": "…", "url": "https://…", "icon_url": "https://…" },
      "fields": [ { "name": "…", "value": "…", "inline": true } ],
      "thumbnail": { "url": "https://…" },
      "image": { "url": "https://…" },
      "footer": { "text": "…", "icon_url": "https://…" },
      "timestamp": "2026-12-14T23:00:00.000Z"
    }
  ],
  "components": [ { "type": 1, "components": [ ] } ]
}
```

`embed.url` só entra se houver `title`; `author`/`footer` só com
`name`/`text`; campo sem `name` ou `value` é descartado; `inline` só
aparece quando `true`; `color` é inteiro (hex convertido).

**Componentes clássicos** — linhas de ação `type: 1` (máx. 5 linhas):

- Botão `type: 2`, `style` 1 primary / 2 secondary / 3 success /
  4 danger / 5 link; `label` e/ou `emoji` (`{name}` ou
  `{name, id, animated?}`); link usa `url` (sem `custom_id`), ação usa
  `custom_id` (sem `url`); `disabled: true` opcional. Máx. 5 por linha.
- Menu string `type: 3` ocupando a linha inteira: `custom_id`,
  `placeholder` opcional, `min_values`/`max_values` (omitidos quando 1),
  `disabled` opcional e `options[]` com `label`, `value` e opcionais
  `description`, `emoji`, `default: true`.

Botões de ação/menus só respondem com o bot (Gateway); via webhook, o
gerador avisa e remove os interativos antes de enviar, mantendo
texto/embed/botões de link. Importar um payload reconstrói o editor
(round-trip).

**Components V2** — com `flags: 32768` (`IS_COMPONENTS_V2`), **sem**
`content`/`embeds`; `username`/`avatar_url` continuam permitidos:

```json
{
  "username": "Sophia | MabGeek",
  "flags": 32768,
  "components": [
    { "type": 17, "accent_color": 8150271, "spoiler": true, "components": [
      { "type": 10, "content": "## Título" },
      { "type": 14, "divider": true, "spacing": 1 },
      { "type": 9,
        "components": [ { "type": 10, "content": "texto da seção" } ],
        "accessory": { "type": 11, "media": { "url": "https://…" } } },
      { "type": 12, "items": [ { "media": { "url": "https://…" } } ] },
      { "type": 1, "components": [ { "type": 2, "style": 5, "label": "…", "url": "https://…" } ] }
    ] }
  ]
}
```

Tipos suportados: container 17, Text Display 10, Separator 14
(`spacing` 1 pequeno / 2 grande), Section 9 (1–3 Text Displays + acessório
Thumbnail 11 opcional), Media Gallery 12 (1–10 itens; o editor corta em
10), linhas de ação 1 com botões/menus clássicos. `accent_color` inteiro
0–16777215 e `spoiler` são opcionais. Exemplos versionados em
`embed-generator/examples/`.

### 6.5 Templates de embed

Exportação/importação JSON e `localStorage`
(`sophia-embed-templates-v1`), sempre sem segredos (chaves com
`webhook|token|secret|password` são removidas ao salvar/exportar):

```json
{
  "kind": "sophia-embed-templates",
  "version": 1,
  "templates": [
    {
      "kind": "sophia-embed-template",
      "version": 1,
      "name": "📣 Anúncio MabGeek",
      "created_at": "2026-12-14T00:00:00.000Z",
      "variables": ["descricao", "mencao", "titulo", "url"],
      "payload": { "username": "Sophia | MabGeek", "content": "{{mencao}}",
                   "embeds": [ { "title": "📣 {{titulo}}" } ] }
    }
  ]
}
```

Variáveis `{{nome}}` (`[A-Za-z0-9_.-]+`) em qualquer texto do payload
(inclusive URLs) são listadas em `variables` (ordenadas) e substituídas ao
aplicar; variável sem valor permanece `{{nome}}`. Importação aceita também
uma lista pura de templates. Há 3 templates embutidos (anúncio, evento/live,
promoção).

### 6.6 Mensagens agendadas (locais)

Exportação/importação JSON e `localStorage`
(`sophia-scheduled-messages-v1`), sem segredos:

```json
{
  "kind": "sophia-scheduled-messages",
  "version": 1,
  "schedules": [
    {
      "kind": "sophia-scheduled-message",
      "version": 1,
      "id": "sched-exemplo",
      "name": "Anúncio de sábado",
      "run_at": "2026-12-19T19:00:00.000Z",
      "recurrence": "weekly",
      "enabled": true,
      "created_at": "2026-12-14T00:00:00.000Z",
      "last_run_at": null,
      "payload": { "username": "Sophia | MabGeek", "embeds": [ ] }
    }
  ]
}
```

`recurrence`: `once` | `daily` | `weekly` (valor inválido na criação vira
`once`; na validação/importação, é erro). Disparo **local**: a página
verifica a cada 30 s e envia os vencidos somente com a página aberta e a
URL do webhook preenchida; após disparar, `once` desativa
(`enabled: false`) e `daily`/`weekly` avança `run_at`, gravando
`last_run_at`. Agendamento 24h no servidor ainda não existe. Importação
aceita também uma lista pura de agendamentos.

### 6.7 Cargos por reação — `reaction_roles.json`

Arquivo compartilhado por bot e painel (caminho:
`SOPHIA_REACTION_ROLES_FILE`, padrão `reaction_roles.json`, fora do Git).
**Lista** JSON de painéis; escrita atômica; relido a cada operação — o
painel salva/publica e o bot online já enxerga, sem reiniciar. O formato
de cada painel é o objeto da API (§3.14), com IDs como texto. Arquivo
ausente/vazio = nenhum painel.

## 7. Variáveis de ambiente

Segredos só por ambiente/cofre — nunca em código, arquivo do repositório,
chat ou captura de tela.

| Variável | Obrigatória para | Padrão | Descrição |
|---|---|---|---|
| `DISCORD_BOT_TOKEN` | CLI de leitura, `sync`, `bot`, `panel` | — | Token do bot. No painel, só no back-end (servidores/canais/cargos e publicar painéis de reação). |
| `DISCORD_CLIENT_ID` | `panel`, `invite-url` (ou `--client-id`) | — | Client ID público da aplicação. |
| `DISCORD_CLIENT_SECRET` | `panel` | — | Client Secret OAuth2; só no back-end. |
| `DISCORD_REDIRECT_URI` | `panel` | — | Idêntica à cadastrada no portal; rota `/auth/discord/callback`. |
| `SOPHIA_SESSION_SECRET` | `panel` | — | Assina sessão/state e deriva chaves dos tokens criptografados; trocar invalida sessões. |
| `DISCORD_OAUTH_SCOPES` | — | `identify guilds` | Escopos separados por espaço; painel força `identify`+`guilds`. |
| `SOPHIA_SESSION_TTL_SECONDS` | — | `604800` (7 dias) | Janela rolante da sessão persistente (renovada a cada uso válido). |
| `SOPHIA_REGISTRY_FILE` | — | `registry.json` | JSON de cadastros/sessões/estado no fallback local. |
| `SOPHIA_COOKIE_SECURE` | — | `true` | `false`/`0`/`no`/`off` desliga `Secure` (só localhost). |
| `SOPHIA_PANEL_HOST` | — | `127.0.0.1` | Endereço do painel (`--host` sobrescreve). |
| `SOPHIA_PANEL_PORT` | — | `8000` | Porta do painel, 1–65535 (`--port` sobrescreve). |
| `SOPHIA_BOT_PREFIX` | — | `!` | Prefixo global, 1–3 caracteres sem espaço. |
| `SOPHIA_BOT_PRESENCE` | — | `MabGeek \| !help` | Presença global do bot; exibida (leitura) no painel. |
| `SOPHIA_BOT_MESSAGE_CONTENT` | — | `1` | `0`/`false`/`no`/`off` desliga a intent privilegiada. |
| `SOPHIA_BOT_MEMBERS` | — | `1` | `0`/`false`/`no`/`off` não pede a intent de membros (sem boas-vindas/despedida). |
| `SOPHIA_STORAGE_BACKEND` | — | automático | `json`/`mongodb`/`sql`/`hybrid`; sem ela, as URIs decidem ([database.md](database.md)). |
| `SOPHIA_MONGODB_URI` | backend `mongodb`/`hybrid` | — | URI do MongoDB (segredo: só no ambiente). |
| `SOPHIA_MONGODB_DATABASE` | — | `sophia` | Nome do banco MongoDB. |
| `SOPHIA_DATABASE_URL` | backend `sql`/`hybrid` | — | `sqlite:///arquivo.db` ou `postgresql://...` (segredo: só no ambiente). |
| `SOPHIA_GUILD_CONFIGS_FILE` | — | `guild_configs.json` | JSON de config por servidor (bot + painel, mesmo caminho). |
| `SOPHIA_BUTTON_ROLES_FILE` | — | `button_roles.json` | JSON de button roles (bot + painel + gerador). |
| `SOPHIA_BUTTON_ROLE_BINDINGS` | — | vazio | JSON (lista, §6.2) semeado no arquivo ao subir o bot. |
| `SOPHIA_REACTION_ROLES_FILE` | — | `reaction_roles.json` | JSON de painéis de cargos por reação (bot + painel, mesmo caminho). |
| `SOPHIA_ADMIN_USER_IDS` | — | vazio | IDs Discord do time com acesso a `/api/admin/*` ([admin-area.md](admin-area.md)); vazio = ninguém. |
| `SOPHIA_AUDIT_EVENTS_FILE` | — | `audit_events.json` | JSON de auditoria no backend local (nos bancos: coleção/tabela `audit_events`). |
| `SOPHIA_ADMIN_USERS_FILE` | — | `admin_users.json` | JSON de contas admin no backend local, só hashes PBKDF2 (nos bancos: coleção/tabela `admin_users`). |
| `DROPBOX_ACCESS_TOKEN` | `sync --dropbox` | — | Token da API do Dropbox (escrita de arquivos). |

## 8. Limites e validações

| Onde | Limite |
|---|---|
| Corpo das rotas com JSON do painel | 64 KiB (65536 bytes); acima → `413` |
| Botões por servidor (painel) | 100; `label` ≤ 80; slug `^[a-z0-9][a-z0-9_-]{0,63}$` |
| Painel de cargos por reação | 1–20 pares (reações/mensagem); título ≤ 256; descrição ≤ 2000; `label` ≤ 80; emoji único no painel |
| `custom_id` de button role | `sophia:role:<slug>` (máx. 100 no Discord; aqui ≤ 76 pelo slug) |
| Prefixo (global e por servidor) | 1–3 caracteres, sem espaço |
| `mention_message` | ≤ 500 caracteres |
| Embed de entrada/saída | título ≤ 256; descrição ≤ 2000; cor 0–16777215; imagem URL http(s) ≤ 2048 |
| Sessão / state OAuth | 7 dias (configurável) / 10 minutos |
| Cache de servidores (painel) | 30 s (usuário e bot) |
| `messages`/`download`/`sync --limit` | ajustado para 1–100 por canal |
| Timeout das chamadas REST ao Discord/Dropbox | 30 s |
| Embed: `content` / `username` | 2000 / 80 caracteres |
| Embed: título / descrição | 256 / 4096 |
| Embed: autor / rodapé | 256 / 2048 |
| Embed: campos | máx. 25; nome 256, valor 1024; total do embed ≤ 6000 |
| Componentes clássicos | máx. 5 linhas; 5 botões/linha; label 80; `custom_id` 100 e único |
| Menu string | máx. 25 opções; placeholder 150; label/value/descrição 100; `value` único; `min_values` 0–25, `max_values` 1–25, `min ≤ max ≤ nº de opções` |
| Components V2 | Text Display ≤ 4000; Section 1–3 textos; galeria 1–10 itens; validação atual rejeita > 40 itens de topo |
| Agendamento local | verificação a cada 30 s, página aberta + webhook preenchido |

## 9. Teste de saúde/online do bot

Há três verificações diferentes — não confundir:

| Verificação | O que prova | O que **não** prova |
|---|---|---|
| `GET /healthz` no painel | processo do **painel** respondendo | bot online, token válido |
| REST do Discord com token do bot (abaixo) ou comando `guilds` | token válido e API do Discord alcançável a partir daquela máquina/rede; lista os servidores do bot | presença online no Gateway |
| Sophia verde no Discord, log `Sophia online como …` ou resposta a `<prefixo>ping` | processo do **bot conectado ao Gateway** (online de verdade) | painel no ar |

Ou seja: REST/`guilds` com sucesso = “conectando” (credencial e rede OK);
online/offline no Discord depende do processo `bot` rodando. Se o REST
responde mas ela está offline, o problema é o processo do bot parado/
travado na VM, não o token.

### 9.1 Via CLI da Sophia (recomendado na VM)

Com o token já exportado no ambiente **daquele terminal** (nunca colado
junto do comando nem em captura de tela):

```bash
cd ~/sophia-assistente-mabgeek
read -s DISCORD_BOT_TOKEN; export DISCORD_BOT_TOKEN   # cole o token, Enter
PYTHONPATH=src python3 -m mabgeek_discord guilds
```

Sucesso (código `0`): JSON com os servidores do bot, ex.
`[{"id": "…", "name": "MAB GEEK"}]`. É a mesma chamada REST do §9.2
(`GET /users/@me/guilds` com `Authorization: Bot …`), feita pelo cliente
somente leitura da Sophia, com timeout de 30 s.

Para o online de verdade, em outro terminal:
`PYTHONPATH=src .venv/bin/python -m mabgeek_discord bot --check`
(valida config e discord.py, sem conectar) e, com o bot rodando, testar
`<prefixo>ping` num canal ou conferir a presença verde e o log de início.

### 9.2 Via REST direto (curl, Postman, SoapUI)

Requisição (somente leitura; **placeholder** — substitua localmente pelo
token do cofre seguro, nunca salve token real em coleção compartilhada,
print, chat ou commit):

```http
GET https://discord.com/api/v10/users/@me/guilds
Authorization: Bot <DISCORD_BOT_TOKEN>
Accept: application/json
User-Agent: SophiaAssistenteMabGeek (https://mabgeek, 0.1.0)
```

- **curl** (lê o token do ambiente, sem exibi-lo no comando):

  ```bash
  curl -sS -w '\nHTTP %{http_code}\n' \
    -H "Authorization: Bot $DISCORD_BOT_TOKEN" \
    -H "Accept: application/json" \
    https://discord.com/api/v10/users/@me/guilds
  ```

- **Postman:** método `GET`, URL acima, aba *Headers* com
  `Authorization: Bot {{DISCORD_BOT_TOKEN}}` usando variável de ambiente
  local/secreta (não a coleção compartilhada), `Accept: application/json`.
- **SoapUI:** projeto REST com o mesmo método/URL/cabeçalhos; guarde o
  token só em propriedade local do ambiente, nunca no XML do projeto
  versionado/compartilhado.

### 9.3 Como interpretar

| Resultado | Significado | Próximo passo |
|---|---|---|
| `200` + lista JSON de servidores | token válido, API alcançável (“conectando”) | se estiver offline no Discord, subir/reiniciar o processo `bot` na VM |
| `200` + `[]` | token válido, bot ainda não entrou em nenhum servidor | usar o link de convite (`invite-url`, §4.7) |
| `401` | token inválido/revogado (ex.: foi redefinido no portal) ou cabeçalho errado — confira o prefixo `Bot ` (não é `Bearer`, que é do OAuth2 do usuário) | gerar token novo no Developer Portal → Bot → Reset Token e exportar de novo; nunca colar o token no Slack |
| `403` | Discord recusou a chamada (permissão/aplicação) | conferir aplicação/bot no portal e se o token é mesmo o do bot (não Client Secret nem chave pública) |
| `429` | rate limit do Discord | aguardar e repetir com calma; não ficar tentando em loop |
| `5xx` | instabilidade do Discord | aguardar e repetir |
| timeout / sem resposta / erro de DNS ou conexão | rede da máquina/VM (internet, DNS, proxy, VM desligada/travada) — não é o token | testar a rede da VM, reiniciar a VM se travada, repetir o `guilds` |
| CLI: `{"error": "Variável de ambiente DISCORD_BOT_TOKEN não definida…"}` | token não exportado **naquele terminal** | `read -s DISCORD_BOT_TOKEN; export DISCORD_BOT_TOKEN` no mesmo terminal e repetir |
| CLI: `{"error": "Discord API respondeu 401: …"}` | mesmo `401` acima, já traduzido pela CLI | idem `401` |

Regra de ouro: token só no cofre seguro e na variável de ambiente do
processo; em documentação, coleção de Postman/SoapUI e captura de tela,
sempre placeholder (`<DISCORD_BOT_TOKEN>`).


## 10. O que ainda não existe

Para não confundir com a referência acima: slash commands, postar embed
pelo painel/comando, handler de menu de seleção, agendamento 24h no
servidor, rate limiting próprio e API
pública para terceiros. Itens planejados vivem nos cards do
Trello e nos guias específicos, marcados como planejados.
