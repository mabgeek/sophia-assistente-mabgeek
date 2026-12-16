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
  (Client Secret só no servidor), abre a sessão **persistente no
  servidor** (cookie HttpOnly assinado) e volta para `/`. O front
  **nunca** cria sessão a partir de `?code=` nem guarda token, sessão,
  estado ou formulário no `localStorage`/`sessionStorage`.
- **Sessão rolante de 7 dias:** cada uso válido rola a validade por mais
  7 dias e renova o cookie; reiniciar o painel não desloga. O access
  token do Discord é renovado pelo refresh token guardado criptografado
  no servidor. Sem uso por 7 dias (ou refresh revogado), a sessão expira
  e as rotas `/api/*` respondem `401` — configurações e estado salvos
  **não** são apagados. **Modo demonstração** é só do protótipo local e
  deve vir sinalizado na tela; em produção, `demo` é sempre `false`.

## Bootstrap e CSRF

`GET /api/frontend/bootstrap` (autenticado) devolve: `demo: false`,
`user`, `csrf_token`, `auth` (URLs e escopos), `session` (persistente,
`expires_at`, `rolling_ttl_seconds`), `guilds` administráveis (marcando
`sophia_present`), `invite_url`, o catálogo `modules` (id, label,
`status`, endpoint-template), `breadcrumb`, `state`, `preferences` e
`persistence`. Toda escrita exige o cabeçalho `X-CSRF-Token` com o
`csrf_token` da sessão; `POST /auth/logout` também.

## Breadcrumb, estado e preferências (persistidos no servidor)

O back-end expõe a trilha pronta para renderizar:
`Início > Painel de controle > <servidor> > <módulo>`, com itens
`{id, label, path, current, guild_id?, module_id?}` (`path` é a rota do
front; `current` é a página atual). Ela vem no bootstrap, no detalhe do
servidor e no envelope de cada módulo — o front só renderiza.

Estado do usuário (servidor selecionado, servidores favoritos
`favorite_guild_ids`, módulo atual, breadcrumb, tema
`system|light|dark` e idioma `pt-BR|en-US|es-ES`) fica no servidor, por
usuário e separado da sessão: é restaurado ao voltar, inclusive após
logout/expiração do token e novo login. Atualizar:

```http
PUT /api/frontend/state
X-CSRF-Token: <csrf_token do bootstrap>
Content-Type: application/json

{"selected_guild_id": "111...", "favorite_guild_ids": ["111..."],
 "current_module_id": "comunidade",
 "theme": "dark", "locale": "pt-BR"}
```

`GET /api/frontend/state` lê o estado atual (incluindo
`favorite_guild_ids`, padrão `[]`). Favoritos são lista de até 100
snowflakes, deduplicada na ordem enviada, só de servidores que o usuário
administra (a Sophia pode ainda não estar neles — fluxo de convite);
limpar é enviar `[]`. Nada de favorito em persistência local paralela:
vale a mesma regra do estado salvo no servidor. O servidor valida módulo,
tema/idioma e o RBAC por `guild_id` (só dono/Administrador/Gerenciar
servidor com a Sophia presente; senão `403`) e **gera o breadcrumb** —
campo `breadcrumb` enviado pelo cliente é recusado. Navegar num módulo
ou no detalhe do servidor também registra a posição atual.

## Gerenciar sessões/dispositivos

O back-end controla as sessões; o front só consome o contrato (sem estado
paralelo no cliente). O bootstrap já traz `sessions` (lista, `current`,
`active_count` e URLs) e `auth.sessions_url`/`state_url`/`bootstrap_url`.

```http
GET    /api/frontend/sessions                 # sessões ativas do usuário
DELETE /api/frontend/sessions/<id>            # revoga uma (X-CSRF-Token)
POST   /api/frontend/sessions/revoke-all      # {"keep_current": true|false}
```

Cada sessão: `{id (referência opaca, não é o session_id), current,
device_label, user_agent, issued_at, last_seen_at, expires_at,
rolling_ttl_seconds, persistent}`. Só sessões do próprio usuário são
visíveis/revogáveis (referência de outra pessoa = `404`); escrita exige
CSRF (`403` sem). Revogar a sessão atual limpa o cookie. Expiração segue
rolante de 7 dias: sessão expirada some da lista e perde acesso.
Revogar/expirar **não** apaga estado/preferências/configurações salvos;
dado não salvo continua perdido (regra abaixo). Toda revogação é
auditada (`auth.session_revoked_by_user`/`auth.sessions_revoked`).
O time, com `users.manage`, usa `GET|DELETE|POST /api/admin/sessions`
(`?user_id=<id Discord>`, CSRF nas escritas) para revogar sessões de um
usuário (ex.: conta comprometida), também com auditoria.

## Persistência: o não salvo é perdido (regra do Dohko)

O servidor é a fonte da verdade. Só persiste o que foi salvo
explicitamente via API. Se o cliente perder a sessão, **alterações não
salvas são perdidas**: não há rascunho local recuperável, e o front não
deve guardar formulário/estado em `localStorage`/`sessionStorage`. Ao
voltar, descartar a edição não salva e recarregar bootstrap/estado/dados
do servidor. O bootstrap expõe a regra em `persistence`:
`{"source": "server", "saved_data_restored": true,
"unsaved_changes_persisted": false, "local_draft_recovery": false}`.

## Módulos por guild_id

`GET /api/guilds/<guild_id>/modules/<modulo>` — RBAC do painel: só
dono/Administrador/Gerenciar servidor **e** Sophia presente no servidor
(senão `403`; módulo inexistente `404`). Envelope único:
`{guild_id, module, demo: false, breadcrumb, state, data, reason?}`.

| Módulo | Status | `data` |
|---|---|---|
| `visao-geral` | implemented | guild, config real, totais de painéis/botões |
| `comunidade` | implemented | painéis de cargos por reação, button roles, endpoints de canais/cargos |
| `seguranca` | implemented | regra de acesso e exigência de CSRF |
| `engajamento` | implemented | boas-vindas/despedida reais da `GuildConfig` |
| `registros` | implemented | eventos de auditoria do guild (últimos 50) |
| `conta` | implemented | usuário da sessão + guild selecionado |
| `moderacao` | implemented | config + casos recentes (manual/automod) e totais |
| `suporte` | implemented | config + fila de tickets e totais por status |
| `conteudo` | implemented | config + anúncios (rascunho/agendado/aprovado/publicado) |
| `voz` | implemented | config de canais temporários (`capabilities.temporary_channels: "config_only"`) |
| `plano` | not_implemented | `subscription: null` + catálogo oficial (Premium Básico R$ 34,99/mês; Completo R$ 59,99/mês) |

Módulo sem back-end **não inventa dado**: `data: null` (ou assinatura
`null`) com `reason`. O front deve mostrar estado vazio/"em breve", não
métricas fictícias como reais.

## Comandos do bot por servidor (tela de comandos)

Contrato fechado para a tela de comandos (toggle por comando):

- `GET /api/guilds/<id>/commands` — sessão + RBAC do servidor. Devolve
  `{guild_id, commands_enabled, prefix, disabled_commands, commands[]}`,
  cada comando `{id, label, description, category, usage, enabled}`.
  O catálogo é o dos comandos **reais** do bot (`ping`, `status`,
  `help`, `embed`); comando novo entra no catálogo do back-end e a tela
  passa a listá-lo sem mudança de contrato.
- `PUT /api/guilds/<id>/commands` — sessão + CSRF + RBAC. Corpo de um
  toggle: `{"command": "embed", "enabled": false}`; ou lista completa:
  `{"disabled_commands": ["embed"]}`. Devolve o mesmo payload do GET já
  atualizado. Comando desconhecido: `400`; sem CSRF/RBAC: `403`.
- O estado é persistido **no servidor, por `guild_id`** (config do
  servidor compartilhada painel/bot): o front não guarda toggle local e
  o bot respeita o desligamento na execução (prefixo e `/embed`).
  `commands_enabled=false` na config desliga todos de uma vez.
- Cargos por reação já têm contrato próprio
  (`GET|POST|PUT|DELETE .../reaction-roles`, `POST .../publish`): o
  painel publica o embed com as reações e o bot atribui/remove o cargo
  (modo `unique` = escolha exclusiva). Ver `reaction-roles.md`.
## Módulos vendáveis: Moderação, Suporte, Conteúdo e Voz

Back-end real dos quatro módulos (núcleo do MVP de janeiro), por
`guild_id`, com o mesmo RBAC do painel e **CSRF em toda escrita**.
Configuração persistida por servidor no mesmo backend dos demais
cadastros (JSON local, MongoDB ou relacional — `docs/database.md`):
coleções/tabelas `guild_module_configs`, `support_tickets`,
`announcements` e `moderation_cases`. Padrão seguro: módulo desligado,
automod desligado, listas vazias — nada age sem o admin ligar.

### Configurar um módulo

```http
PUT /api/guilds/<guild_id>/modules/<moderacao|suporte|conteudo|voz>/config
X-CSRF-Token: <csrf_token do bootstrap>

{"enabled": true, "settings": { ...parcial, só campos do módulo... }}
```

Validação estrita: campo desconhecido, tipo errado ou valor fora da
faixa → `400` com o motivo (nada é ignorado em silêncio). Resposta:
`{module_id, data}` com o mesmo `data` do `GET` do módulo.

| Módulo | `settings` |
|---|---|
| `moderacao` | `log_channel_id`, `automod_enabled`, `blocked_words` (≤50, palavra inteira), `block_invite_links`, `block_links`, `max_mentions` (0–20, 0=sem limite), `automod_action` (`delete`/`warn`), `warn_message` (≤300) |
| `suporte` | `support_channel_id`, `staff_role_id`, `welcome_message` (≤500), `categories` (1–10, padrão `["geral"]`) |
| `conteudo` | `default_channel_id`, `require_approval` |
| `voz` | `lobby_channel_id`, `naming_template` (exige `{user}`), `default_user_limit` (0–99), `default_bitrate_kbps` (8–384), `auto_delete_empty` |

IDs de canal/cargo são snowflakes em texto ou `null`.

### Moderação

- **Automod básico no bot (Gateway):** com módulo + `automod_enabled`
  ligados, mensagem com palavra bloqueada, convite de outro servidor,
  link (se bloqueado) ou menções acima do limite é apagada
  (`automod_action: "delete"`, exige *Gerenciar mensagens*) ou só
  advertida (`"warn"`), com aviso no canal e caso `automod_block`
  registrado. Bots e DM nunca são barrados.
- **Ação manual:** `POST .../modules/moderacao/cases` com
  `{action: "warn"|"note"|"timeout"|"kick"|"ban", target_user_id,
  reason?, duration_minutes?}` (timeout: 1–40320 min). Timeout/kick/ban
  executam no Discord pelo bot **antes** de registrar — sem
  permissão/hierarquia, responde `502` e nada fica registrado como
  feito. `warn`/`note` registram o caso (e postam no `log_channel_id`,
  se configurado; resposta traz `log_posted`). O convite do bot já pede
  *Expulsar/Banir/Moderar membros* (sem Administrator).

### Suporte (fila de tickets)

- `POST .../modules/suporte/tickets` `{subject, description?,
  category?, priority?: "low"|"normal"|"high"}` → `201 {ticket}`
  (solicitante = usuário da sessão; categoria precisa existir na
  config do servidor).
- `PUT .../modules/suporte/tickets/<ticket_id>` `{status?:
  "open"|"in_progress"|"resolved"|"closed", priority?, category?,
  assigned_to_user_id?}`. Ticket de outro servidor → `404`.
- O `GET` do módulo traz os 100 tickets recentes e totais por status.

### Conteúdo (anúncios)

- `POST .../modules/conteudo/announcements` `{title, body?,
  channel_id?, scheduled_for?, status?: "draft"|"scheduled"}` →
  `201`. Sem `channel_id`, usa o canal padrão da config.
  `scheduled_for` é ISO-8601 no futuro.
- `PUT|DELETE .../announcements/<id>` edita/exclui (publicado não).
- `POST .../announcements/<id>/approve` aprova; com
  `require_approval` ligado, publicar sem aprovar → `400`.
- `POST .../announcements/<id>/publish` publica **agora**, como a
  Sophia (embed única título+corpo), e guarda `message_id`/
  `published_at`. Nesta etapa o agendamento é **rascunho persistido**
  com data — a publicação é manual/aprovada pelo painel
  (`capabilities.scheduled_execution: "persisted_draft"`); o executor
  automático no horário é a etapa seguinte, sem fingir que já roda.

### Voz

Configuração persistida dos canais temporários (canal de espera,
modelo de nome com `{user}`, limite de usuários, bitrate e apagar sala
vazia). A criação automática de canais pelo bot é a etapa seguinte; o
payload declara `capabilities.temporary_channels: "config_only"` para
o front não prometer o que ainda não executa.

## Escrita (já existente, reusar)

- `PUT /api/guilds/<id>/config` — config/boas-vindas (CSRF), incluindo
  `mention_channel_id`: canal único onde a Sophia responde a menção
  (sem canal = não responde a menção no servidor, anti-spam).
- `GET|POST|PUT|DELETE /api/guilds/<id>/reaction-roles[/<panel>]` e
  `POST .../publish` — cargos por reação (CSRF).
- `PUT /api/guilds/<id>/button-roles`, `GET .../channels|roles`.

Referência completa: [api.md](api.md) e [openapi.yaml](openapi.yaml).
