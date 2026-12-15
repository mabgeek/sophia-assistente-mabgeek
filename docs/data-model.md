# Modelo de dados — MER e MongoDB (proposta)

> **Status: proposta para avaliação.** O card
> [“Definir MER e SGBD do banco de dados (Cléo Gomes e Michel Piroutek)”](https://trello.com/c/n7cjaybM)
> atribui a decisão final do MER/SGBD ao Cléo Gomes e ao Michel Piroutek.
> Este documento propõe um modelo completo — conceitual, lógico e físico
> (MongoDB) — para eles avaliarem, ajustarem e aprovarem. As entidades e
> repositories já estão implementados em `bot/registry.py` (ligados ao
> MongoDB pela fábrica de `bot/storage.py`, com fallback JSON/SQL) e os
> scripts em [`deploy/mongodb/`](../deploy/mongodb/) criam coleções,
> validadores e índices compatíveis com o código que já existe.

Contexto: a Sophia já persiste três agregados (configuração por servidor,
painéis de cargos por reação e botões de cargo) em MongoDB, relacional ou
JSON local, conforme [database.md](database.md). Este modelo formaliza
esses dados e propõe as coleções seguintes: usuário, sessão do painel,
evento/auditoria, template/agendamento de embed e **membro do time de
desenvolvimento**.

## Princípios

1. **Snowflake do Discord é identificador externo, não número de cálculo.**
   IDs de servidor, canal, cargo, mensagem e usuário são guardados como
   **texto** no modelo-alvo (evita perda de precisão em JavaScript, onde
   inteiros acima de 2^53 não são exatos). Hoje há mistura: `guild_configs`
   e `button_role_bindings` gravam inteiros, `reaction_role_panels` grava
   texto. Os validadores propostos aceitam **inteiro ou texto numérico**
   durante a transição, para não quebrar o código atual; a padronização
   para texto é uma decisão a aprovar (ver “Decisões em aberto”).
2. **Um documento por agregado**, como já fazem os repositories
   (`bot/storage.py`): a Sophia lê/escreve o agregado inteiro, sem joins.
3. **Referências, não cópias, para o que é do Discord.** Canal, cargo e
   mensagem não são entidades da Sophia: guardamos só o snowflake. Nome de
   servidor/cargo é cache de exibição, nunca fonte da verdade.
4. **Segredo nenhum no banco em texto puro.** Token do bot, Client Secret e
   URL de webhook nunca são persistidos. Sessão do painel, se um dia for
   persistida, guarda só o hash do `session_id` e o access token do
   Discord **criptografado** (ver `panel_sessions`).
5. **Dados pessoais mínimos.** Usuário e membro do time guardam só o
   necessário para operar o painel e auditar ações: nome de exibição,
   papel/função e IDs de trabalho. Nada de documento, endereço, telefone
   pessoal ou dado sensível.

## MER conceitual/lógico

Entidades (o que a Sophia conhece) e relacionamentos:

- **Servidor (guild)** — servidor do Discord onde a Sophia está. Identificado
  pelo `guild_id`. Tem exatamente uma **configuração** vigente.
- **Configuração do servidor** — prefixo, toggles, mensagem de menção e os
  embeds/canais de boas-vindas e despedida daquele servidor.
- **Painel de cargos por reação** — uma mensagem de um canal com pares
  emoji → cargo e um modo (`normal`, `unique`, `binding`, `verify`,
  `drop`, `reversed`). O **par emoji–cargo** é entidade fraca do painel
  (não existe fora dele; no máximo 20 por painel, limite do Discord).
- **Botão de cargo** — associação `custom_id` (`sophia:role:<slug>`) →
  cargo, opcionalmente vinculada a um servidor.
- **Usuário** — identidade Discord que fez login no painel via SSO
  (`identify` + `guilds`). Não guarda senha nem token em texto puro.
- **Sessão do painel** — login vigente de um usuário (hoje só em memória;
  coleção proposta para quando o painel precisar sobreviver a reinício /
  escalar em X — ver DAS).
- **Evento/auditoria** — registro append-only de “quem fez o quê, quando”:
  login, mudança de configuração, publicação de painel, entrada/saída de
  membro, erro relevante. Alimenta a visão privada de administração.
- **Template de embed** — modelo reutilizável do gerador de embeds, com
  variáveis `{{nome}}` (hoje só no navegador/`localStorage`).
- **Agendamento de embed** — envio programado de um payload (hoje local, com
  a página aberta; coleção proposta para o agendador do bot).
- **Usuário de administração** — login usuário/senha da área privada do
  time (senha guardada só como hash PBKDF2). Tem **perfis** e pode estar
  ligado a um membro do time.
- **Perfil** — papel de acesso (RBAC), ex.: `admin`, `developer`,
  `project_manager`, `viewer`. Tem **permissões**.
- **Permissão** — agrupamento que **libera funcionalidades**, ex.:
  `panel.edit` libera editar configuração, publicar cargos por reação etc.
- **Funcionalidade** — capacidade liberável do painel/bot, ex.:
  `dashboard.view`, `team.manage`, `embeds.schedule`.
- **Empresa** — cliente que contrata a Sophia; dona dos usuários da
  aplicação, das categorias próprias e dos tokens (pedido do Sr. Cléo em
  2026-12-15, via Dohko).
- **Usuário da aplicação** — cliente identificado pelo SSO do Discord
  (`discord_user_id`), ligado a uma **empresa** e a **perfis**. Diferente
  do usuário de administração do time.
- **Categoria** — agrupa **menus** e **funcionalidades** (ex.: moderação);
  pode ser global ou de uma empresa.
- **Menu** — item de navegação do painel dentro de uma categoria,
  opcionalmente ligado à funcionalidade que o libera.
- **Subfuncionalidade** — parte liberável de uma funcionalidade.
- **Token de acesso** — amarra usuário da aplicação + empresa + perfis.
  Só o **hash** é gravado; o texto puro aparece uma única vez na emissão.
  Validade **rolante de 7 dias**: cada uso válido (SSO Discord do mesmo
  usuário + token) empurra `expires_at` para agora+7 dias. Expirado,
  revogado ou com usuário/empresa desativados, o acesso cai mesmo com o
  SSO válido. Referência de comportamento: Keycloak; **decisão**: não
  adotar Keycloak como dependência externa nesta etapa (a VM local ainda
  é o ambiente, e o modelo acima já entrega expiração rolante/revogação);
  reavaliar na migração para a nuvem, mantendo as entidades como fonte
  da verdade ou sincronizando-as com o provedor.
- **Membro do time** — pessoa do time de desenvolvimento da MabGeek:
  nome, papel/função, contatos de trabalho, IDs Discord/GitHub/Slack/Trello
  quando aplicável e se está ativo. É o cadastro organizacional que liga
  a pessoa às ações auditadas e ao acesso de administração do painel.
  Não confundir com **Usuário**: usuário é a identidade de login Discord;
  membro do time é o cadastro interno. Os dois se ligam pelo
  `discord_user_id`, quando a pessoa já entrou no painel.

```mermaid
erDiagram
    SERVIDOR ||--|| CONFIGURACAO : "tem"
    SERVIDOR ||--o{ PAINEL_REACAO : "possui"
    PAINEL_REACAO ||--|{ PAR_EMOJI_CARGO : "contém (1 a 20)"
    SERVIDOR ||--o{ BOTAO_CARGO : "possui (opcional)"
    SERVIDOR ||--o{ TEMPLATE_EMBED : "possui (opcional)"
    SERVIDOR ||--o{ AGENDAMENTO_EMBED : "recebe (opcional)"
    USUARIO ||--o{ SESSAO_PAINEL : "abre"
    USUARIO ||--o{ EVENTO_AUDITORIA : "gera como ator"
    SERVIDOR ||--o{ EVENTO_AUDITORIA : "contexto (opcional)"
    MEMBRO_TIME ||--o| USUARIO : "liga-se por discord_user_id"
    MEMBRO_TIME ||--o{ EVENTO_AUDITORIA : "responde por (time)"
    MEMBRO_TIME ||--o| USUARIO_ADMIN : "pode ter login"
    USUARIO_ADMIN }o--o{ PERFIL : "tem"
    PERFIL }o--o{ PERMISSAO : "tem"
    PERMISSAO }o--o{ FUNCIONALIDADE : "libera"
    TEMPLATE_EMBED ||--o{ AGENDAMENTO_EMBED : "origina (opcional)"
    EMPRESA ||--o{ USUARIO_APLICACAO : "possui"
    EMPRESA ||--o{ CATEGORIA : "possui (opcional)"
    EMPRESA ||--o{ TOKEN_ACESSO : "dona"
    USUARIO_APLICACAO }o--o{ PERFIL : "tem"
    USUARIO_APLICACAO ||--o{ TOKEN_ACESSO : "recebe"
    TOKEN_ACESSO }o--o{ PERFIL : "libera (na emissão)"
    CATEGORIA ||--o{ MENU : "agrupa"
    CATEGORIA ||--o{ FUNCIONALIDADE : "agrupa (opcional)"
    MENU }o--o| FUNCIONALIDADE : "liberado por (opcional)"
    FUNCIONALIDADE ||--o{ SUBFUNCIONALIDADE : "contém"

    SERVIDOR {
        string guild_id PK "snowflake Discord"
        string guild_name "cache de exibição"
        boolean active "Sophia está no servidor"
    }
    CONFIGURACAO {
        string guild_id PK,FK
        string prefix "1-3 caracteres"
        boolean commands_enabled
        boolean mention_reply_enabled
        boolean button_roles_enabled
        boolean reaction_roles_enabled
        string mention_message "até 500 caracteres"
        boolean welcome_enabled
        string welcome_channel_id "snowflake ou null"
        string welcome_title
        string welcome_description
        int welcome_color "0 a 16777215"
        string welcome_image_url
        boolean farewell_enabled
        string farewell_channel_id "snowflake ou null"
        string farewell_title
        string farewell_description
        int farewell_color
        string farewell_image_url
    }
    PAINEL_REACAO {
        string id PK "id interno da Sophia"
        string guild_id FK
        string channel_id "snowflake"
        string message_id "snowflake ou null"
        string title
        string description
        string mode "normal|unique|binding|verify|drop|reversed"
    }
    PAR_EMOJI_CARGO {
        string emoji_key "emoji Unicode ou nome:id"
        string emoji_id "snowflake ou null"
        boolean animated
        string role_id "snowflake do cargo"
        string label "até 80 caracteres"
    }
    BOTAO_CARGO {
        string custom_id PK "sophia:role:slug"
        string guild_id FK "opcional (legado global)"
        string role_id "snowflake do cargo"
        string label
    }
    USUARIO {
        string user_id PK "snowflake Discord"
        string username
        string global_name
        string avatar "hash do avatar"
        datetime first_login_at
        datetime last_login_at
    }
    SESSAO_PAINEL {
        string session_id_hash PK "hash, nunca o id puro"
        string user_id FK
        datetime issued_at
        datetime expires_at "TTL"
        string csrf_token_hash "hash"
    }
    EVENTO_AUDITORIA {
        string id PK
        datetime occurred_at
        string action "login|config_update|panel_publish|member_join|..."
        string actor_id "quem fez (opcional)"
        string actor_name
        string guild_id FK "contexto (opcional)"
        object details "sem segredos"
    }
    TEMPLATE_EMBED {
        string id PK
        string guild_id FK "opcional"
        string owner_user_id FK "opcional"
        string name
        array variables "nomes {{variavel}}"
        object payload "embed/componentes, sem webhook"
        datetime created_at
        datetime updated_at
    }
    AGENDAMENTO_EMBED {
        string id PK
        string guild_id FK "opcional"
        string channel_id "snowflake de destino"
        string template_id FK "opcional"
        string name
        datetime run_at
        string recurrence "once|daily|weekly"
        boolean enabled
        datetime last_run_at
        object payload "sem webhook"
    }
    USUARIO_ADMIN {
        string username PK "login, minúsculas (_id)"
        string password_hash "PBKDF2, nunca senha pura"
        string profile FK "perfil RBAC"
        boolean disabled
        string created_by
    }
    PERFIL {
        string id PK "código: admin|developer|..."
        string name
        array permission_ids FK
        boolean active
    }
    PERMISSAO {
        string id PK "código: panel.edit|..."
        string name
        array feature_ids FK "funcionalidades liberadas"
        boolean active
    }
    FUNCIONALIDADE {
        string id PK "código: dashboard.view|..."
        string name
        boolean active
    }
    MEMBRO_TIME {
        string id PK "id interno da Sophia"
        string name
        string role "tech_leader|developer|project_manager|..."
        string panel_access "none|viewer|admin"
        boolean active
        string work_email "opcional, só trabalho"
        string discord_user_id "snowflake, único quando presente"
        string github_login
        string slack_user_id
        string trello_username
        datetime created_at
        datetime updated_at
    }
```

Cardinalidades em palavras:

- Servidor **1—1** configuração (a configuração nasce com padrões seguros
  quando a Sophia entra e fica `active=false` quando ela sai, sem apagar).
- Servidor **1—N** painéis de reação, botões de cargo, templates e
  agendamentos; painel **1—N** pares emoji–cargo (1 a 20, emoji único no
  painel).
- Usuário **1—N** sessões e eventos de auditoria como ator.
- Membro do time **1—0..1** usuário (ligação pelo `discord_user_id`),
  **1—0..1** usuário de administração e **1—N** eventos de auditoria como
  responsável interno.
- **RBAC**: usuário de administração **N—N** perfis, perfil **N—N**
  permissões, permissão **N—N** funcionalidades. A funcionalidade efetiva
  do usuário é a união das funcionalidades das permissões dos perfis
  ativos dele (`AuthorizationService.can` em `bot/registry.py`).
- Evento de auditoria referencia servidor e ator de forma opcional
  (evento de sistema pode não ter ator nem servidor).

## Modelo físico MongoDB

Banco padrão: `sophia` (`SOPHIA_MONGODB_DATABASE`). Coleções:

| Coleção | Status | `_id` | Conteúdo |
|---|---|---|---|
| `guild_configs` | **existe** | `guild_id` | Configuração por servidor (documento do agregado) |
| `reaction_role_panels` | **existe** | id do painel | Painel + pares embutidos |
| `button_role_bindings` | **existe** (modo `mongodb`; no `hybrid` vai ao relacional) | `custom_id` | Botão de cargo |
| `users` | implementada (repository) | `user_id` (texto) | Identidade Discord do login no painel |
| `panel_sessions` | implementada (repository) | hash do `session_id` | Sessão persistida com TTL |
| `audit_events` | implementada (repository) | id interno | Registro de eventos/auditoria |
| `embed_templates` | implementada (repository) | id interno | Templates do gerador de embeds |
| `scheduled_messages` | implementada (repository) | id interno | Agendamentos de embed |
| `team_members` | implementada (repository) | id interno | Time de desenvolvimento |
| `admin_users` | implementada (repository) | id interno | Usuários de administração (usuário/senha em hash, perfis) |
| `profiles` | implementada (repository + seed) | código do perfil | Perfis RBAC |
| `permissions` | implementada (repository + seed) | código da permissão | Permissões RBAC |
| `features` | implementada (repository + seed) | código da funcionalidade | Funcionalidades liberáveis |

### Documentos de exemplo

IDs abaixo são fictícios (formato snowflake), só para ilustrar a forma.

`guild_configs` (como o código grava hoje; snowflakes inteiros):

```json
{
  "_id": 123456789012345678,
  "guild_id": 123456789012345678,
  "guild_name": "Servidor Exemplo",
  "prefix": "!",
  "commands_enabled": true,
  "mention_reply_enabled": true,
  "button_roles_enabled": true,
  "reaction_roles_enabled": true,
  "welcome_enabled": true,
  "mention_message": "",
  "welcome_channel_id": 123456789012345679,
  "welcome_title": "Bem-vindo(a), {usuario}! 👋",
  "welcome_description": "{usuario} entrou no servidor **{servidor}**.",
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
```

`reaction_role_panels` (como o código grava hoje; snowflakes em texto):

```json
{
  "_id": "a1b2c3d4e5f6",
  "id": "a1b2c3d4e5f6",
  "guild_id": "123456789012345678",
  "channel_id": "123456789012345680",
  "message_id": "123456789012345681",
  "title": "Escolha seus cargos",
  "description": "Reaja para receber o cargo.",
  "mode": "unique",
  "pairs": [
    {
      "emoji": "🎮",
      "emoji_key": "🎮",
      "emoji_name": "🎮",
      "emoji_id": null,
      "animated": false,
      "role_id": "123456789012345682",
      "label": "Games"
    }
  ]
}
```

`button_role_bindings` (como o código grava hoje):

```json
{
  "_id": "sophia:role:games",
  "custom_id": "sophia:role:games",
  "role_id": 123456789012345682,
  "label": "Games",
  "guild_id": 123456789012345678
}
```

`users` (proposta):

```json
{
  "_id": "123456789012345690",
  "user_id": "123456789012345690",
  "username": "usuario.exemplo",
  "global_name": "Usuário Exemplo",
  "avatar": null,
  "first_login_at": { "$date": "2026-12-15T00:00:00Z" },
  "last_login_at": { "$date": "2026-12-15T00:00:00Z" }
}
```

`panel_sessions` (proposta — sem token em texto puro):

```json
{
  "_id": "<sha256-do-session-id>",
  "user_id": "123456789012345690",
  "issued_at": { "$date": "2026-12-15T00:00:00Z" },
  "expires_at": { "$date": "2026-12-22T00:00:00Z" },
  "csrf_token_hash": "<sha256-do-csrf-token>",
  "access_token_ciphertext": "<token do Discord criptografado no app, ou ausente>"
}
```

`audit_events` (proposta):

```json
{
  "_id": "evt-exemplo-0001",
  "id": "evt-exemplo-0001",
  "occurred_at": "2026-12-15T00:00:00+00:00",
  "actor_id": "123456789012345690",
  "actor_name": "pessoa.exemplo",
  "action": "config_update",
  "guild_id": "123456789012345678",
  "details": { "fields": ["prefix", "welcome_enabled"] }
}
```

`embed_templates` (proposta; payload sem URL de webhook):

```json
{
  "_id": "tpl-exemplo-0001",
  "guild_id": "123456789012345678",
  "owner_user_id": "123456789012345690",
  "name": "📣 Anúncio MabGeek",
  "variables": ["titulo", "descricao"],
  "payload": {
    "embeds": [
      { "title": "📣 {{titulo}}", "description": "{{descricao}}", "color": 8150271 }
    ]
  },
  "created_at": { "$date": "2026-12-15T00:00:00Z" },
  "updated_at": { "$date": "2026-12-15T00:00:00Z" }
}
```

`scheduled_messages` (proposta; destino é canal, envio pelo bot):

```json
{
  "_id": "sched-exemplo-0001",
  "guild_id": "123456789012345678",
  "channel_id": "123456789012345680",
  "template_id": "tpl-exemplo-0001",
  "name": "Anúncio de sábado",
  "run_at": { "$date": "2026-12-19T22:00:00Z" },
  "recurrence": "weekly",
  "enabled": true,
  "last_run_at": null,
  "payload": { "embeds": [{ "title": "🎮 Live de sábado" }] },
  "created_at": { "$date": "2026-12-15T00:00:00Z" },
  "updated_at": { "$date": "2026-12-15T00:00:00Z" }
}
```

`team_members` (proposta; exemplo totalmente fictício):

```json
{
  "_id": "tm-exemplo-0001",
  "name": "Pessoa Exemplo",
  "role": "developer",
  "panel_access": "admin",
  "active": true,
  "work_email": "pessoa.exemplo@mabgeek.example",
  "discord_user_id": "123456789012345690",
  "github_login": "pessoa-exemplo",
  "slack_user_id": "U0000000000",
  "trello_username": "pessoaexemplo",
  "created_at": { "$date": "2026-12-15T00:00:00Z" },
  "updated_at": { "$date": "2026-12-15T00:00:00Z" }
}
```

RBAC (`features` → `permissions` → `profiles` → `admin_users`), semeado
pelo `init.js`/`rbac-seed` e sem nenhum usuário criado:

```json
{ "_id": "team.manage", "id": "team.manage",
  "name": "Gerenciar time de desenvolvimento", "active": true }
{ "_id": "team.manage", "id": "team.manage", "name": "Gerenciar time e acessos",
  "feature_ids": ["team.view", "team.manage", "admin_users.manage"],
  "active": true }
{ "_id": "admin", "id": "admin", "name": "Administrador",
  "permission_ids": ["panel.view", "panel.edit", "team.manage", "audit.view"],
  "active": true }
{ "_id": "pessoa.exemplo", "username": "pessoa.exemplo",
  "password_hash": "pbkdf2_sha256$600000$<salt-base64>$<hash-base64>",
  "disabled": false, "profile": "admin",
  "permissions": ["dashboard.view", "events.view", "users.manage"],
  "created_at": "2026-12-15T00:00:00+00:00", "created_by": "" }
```

Criar o primeiro usuário de administração (senha pedida sem aparecer,
guardada só em hash; o comando semeia o RBAC antes):

```bash
PYTHONPATH=src python3 -m mabgeek_discord panel-admin create <username>
PYTHONPATH=src python3 -m mabgeek_discord rbac-seed   # só o catálogo RBAC
```

Regras do cadastro do time:

- `role`: `tech_leader`, `developer`, `project_manager`, `product_owner`,
  `designer`, `qa`, `devops` ou `other`.
- `panel_access`: `none` (só cadastro), `viewer` (vê a área do time) ou
  `admin` (administra). A autorização da área privada do painel pode ler
  daqui no futuro; enquanto isso, a lista de IDs por ambiente continua
  sendo a fonte/bootstrap — decisão em aberto abaixo.
- Contatos são só de trabalho e opcionais (`work_email` pode ser `null`).
  Nada de dado pessoal sensível, documento ou segredo nesta coleção.
- `active=false` desliga o acesso sem apagar o histórico de auditoria.
- Cada ID externo é único quando presente (índices únicos parciais).

### Índices

| Coleção | Índice | Para quê |
|---|---|---|
| `guild_configs` | `{ active: 1 }` | Listar servidores onde a Sophia está |
| `reaction_role_panels` | `{ guild_id: 1 }` | Painéis de um servidor |
| `reaction_role_panels` | único parcial `{ guild_id: 1, channel_id: 1, message_id: 1 }` (`message_id` texto) | Uma mensagem, um painel (`find_by_message`) |
| `button_role_bindings` | `{ guild_id: 1 }` | Botões de um servidor |
| `users` | `{ last_login_at: -1 }` | Logins recentes na área do time |
| `panel_sessions` | TTL `{ expires_at: 1 }` (`expireAfterSeconds: 0`) | Sessão expira sozinha |
| `panel_sessions` | `{ user_id: 1 }` | Sessões de um usuário (revogar todas) |
| `audit_events` | `{ guild_id: 1, occurred_at: -1 }` | Histórico de um servidor |
| `audit_events` | `{ actor_id: 1, occurred_at: -1 }` | Histórico de um ator |
| `audit_events` | `{ action: 1, occurred_at: -1 }` | Filtrar por ação |
| `embed_templates` | `{ guild_id: 1, name: 1 }`, `{ owner_user_id: 1 }` | Templates do servidor/dono |
| `scheduled_messages` | `{ enabled: 1, run_at: 1 }` | Próximos disparos do agendador |
| `scheduled_messages` | `{ guild_id: 1, run_at: 1 }` | Agendamentos de um servidor |
| `team_members` | `{ active: 1, role: 1 }` | Time ativo por papel |
| `team_members` | único parcial `{ discord_user_id: 1 }` (texto) | Ligar login Discord ao cadastro |
| `team_members` | único parcial `{ github_login: 1 }`, `{ slack_user_id: 1 }`, `{ trello_username: 1 }` | Sem duplicar identidade externa |

### Validação (JSON Schema)

Os validadores ficam em [`deploy/mongodb/init.js`](../deploy/mongodb/init.js)
(`$jsonSchema`, `validationLevel: "moderate"`, `validationAction: "error"`).
Resumo das regras:

- Campos obrigatórios e tipos de cada coleção, enums (`mode`, `recurrence`,
  `role`, `panel_access`) e limites que o domínio já valida (prefixo 1–3,
  `mention_message` até 500, título/descrição/cor dos embeds de evento,
  1–20 pares por painel, label até 80).
- Snowflake aceito como inteiro positivo **ou** texto numérico nas coleções
  que já existem (transição); nas coleções novas, só texto.
- Campos extras são permitidos (`additionalProperties` livre): o modelo
  evolui sem travar escrita antiga durante deploy.
- `moderate` valida inserções e atualizações de documentos já válidos, sem
  bloquear a correção de documento legado fora do padrão.

### Scripts de criação

```bash
# Com o docker-compose.yml atual no ar (MongoDB já saudável):
docker compose exec -T mongodb mongosh --quiet \
  -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
  --authenticationDatabase admin \
  --eval "process.env.SOPHIA_MONGODB_DATABASE = process.env.SOPHIA_MONGODB_DATABASE || 'sophia'" \
  < deploy/mongodb/init.js
```

Na prática, as variáveis acima são as do `.env` do Compose; se preferir,
rode de dentro do container ou aponte o `mongosh` para a URI do ambiente
(Atlas/VM) — o script só usa o nome do banco de
`SOPHIA_MONGODB_DATABASE` (padrão `sophia`) e **nenhum segredo**.
Detalhes e verificação em [`deploy/mongodb/README.md`](../deploy/mongodb/README.md).

O `init.js` é **idempotente**: cria a coleção se não existir, reaplica o
validador com `collMod` e cria os índices (criar índice existente é
no-op). Rodar de novo não apaga dado nenhum.

> Atenção ao volume existente: scripts em `/docker-entrypoint-initdb.d/`
> da imagem `mongo` só rodam na **primeira** inicialização, com o volume
> vazio. Para o volume que já existe, rode o `init.js` manualmente como
> acima. Montar `deploy/mongodb/` nesse diretório é opcional e só ajuda
> instalações novas.

## Migração do JSON atual

Hoje, sem banco configurado, bot e painel compartilham
`guild_configs.json`, `reaction_roles.json` e `button_roles.json`. Caminho
proposto, sem downtime relevante para a escala atual:

1. Subir o MongoDB (Compose ou Atlas) e rodar `deploy/mongodb/init.js`.
2. Importar cada JSON para a sua coleção, com o `_id` certo:
   `guild_configs.json` é um objeto por `guild_id` (cada valor vira um
   documento com `_id = guild_id`); `reaction_roles.json` e
   `button_roles.json` são listas (cada item vira um documento com
   `_id = id`/`custom_id`). Importação com upsert (`replaceOne` por `_id`),
   conferindo contagens antes/depois.
3. Apontar bot e painel para o mesmo backend (`SOPHIA_MONGODB_URI` +
   `SOPHIA_STORAGE_BACKEND=mongodb`, ou `hybrid` mantendo botões no
   relacional) e reiniciar os dois processos juntos.
4. Validar: Sophia online, `!ping`, painel abre, config de um servidor
   confere, painel de reação existente continua respondendo.
5. Manter os JSON como backup frio por um período; rollback é voltar as
   variáveis para `json` e reiniciar (os arquivos não foram apagados).

Templates e agendamentos hoje vivem no navegador
(`sophia-embed-templates`/`sophia-scheduled-messages`); a migração deles é
importar o JSON exportado para `embed_templates`/`scheduled_messages`
quando o painel/bot passarem a lê-los do banco — funcionalidade futura,
não só troca de armazenamento.

## Decisões em aberto (para Cléo Gomes e Michel Piroutek)

1. **SGBD relacional definitivo** e o que fica nele no modo `hybrid`
   (hoje: botões de cargo; proposta: manter assim e o restante no MongoDB).
2. **Padronizar snowflake como texto** em todas as coleções (exige ajuste
   nos adaptadores de `guild_configs`/`button_role_bindings` e migração
   dos documentos inteiros existentes).
3. **`custom_id` de botão único global ou por servidor?** Hoje é global
   (`_id = custom_id`): o mesmo slug em dois servidores colide. Proposta:
   `_id` composto `"<guild_id>:<custom_id>"` quando houver servidor.
4. **Sessão do painel persistida?** Se sim, access token do Discord
   criptografado no app (chave só no ambiente) ou novo login a cada
   reinício/escala. Proposta: persistir com TTL e token criptografado.
5. **Retenção da auditoria**: guardar tudo, ou TTL (ex.: 180 dias) em
   `audit_events`? Proposta: sem TTL até a área do time existir; revisar
   com volume real.
6. **Fonte da autorização da área do time**: RBAC
   (`admin_users` → `profiles` → `permissions` → `features`) e/ou
   `team_members.panel_access`, com a lista de IDs por ambiente só como
   bootstrap de emergência. Proposta: RBAC como fonte, nessa ordem.
7. **Escopo de template/agendamento**: por servidor, por usuário ou os
   dois (modelo acima aceita os dois; a GUI decide).
