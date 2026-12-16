# Documento de Arquitetura de Software (DAS) — Sophia

Documento vivo da arquitetura da **Sophia — Assistente MabGeek**: visão,
contexto, requisitos arquiteturais, decisões (ADRs), módulos, diagramas UML
(em Mermaid, renderizados pelo GitHub), implantação, qualidade e
escalabilidade. Para o padrão de código e processo, veja
[development-standard.md](development-standard.md); para as interfaces, veja
[api.md](api.md) e [openapi.yaml](openapi.yaml).

| Item | Valor |
|---|---|
| Versão do documento | 2.3 (16/12/2026) |
| Baseline descrita | `develop` de 16/12/2026 até o PR nº 53 (v0.8.1) + desenho gateway/tokens/comercial da §5.5 + as 3 peças da §1.1 |
| Stack | Python 3.12 (back-end) · TypeScript (tipos/front) · Discord API v10 (REST + Gateway) |
| Persistência | MongoDB + relacional (PostgreSQL/SQLite), JSON como fallback local |
| Implantação | AWS (decisão do Sr. Cléo: tudo na AWS); homologação em implantação, produção blue/green com gate/GMUD |
| Aprovação | Dohko (Tech Leader) aprova PRs; Sr. Cléo decide produto/negócio |

> Convenção deste documento: **implementado** é o que está na `develop` (ou
> em PR citado); **planejado** é intenção registrada, ainda sem código.
> Nada aqui promete funcionalidade que não exista.

## 1. Visão e objetivos

A Sophia é a assistente da MabGeek no Discord. Ela nasceu como cliente
**somente leitura** para recuperar roteiros, pautas e arquivos dos canais da
equipe e evoluiu para uma plataforma de bot multi-servidor, comparável em
experiência a bots como Loritta e Carl-bot (referências de UX; nenhum código
de terceiros é copiado):

- bot online no Gateway (presença, comandos, menções, button roles);
- convite público para qualquer servidor, com configuração por servidor;
- painel web de administração com login pelo Discord (SSO OAuth2);
- gerador de embeds (builder visual, templates, agendamento local,
  Components V2) e publicação por webhook/bot;
- cargos por reação estilo Carl-bot (painéis emoji → cargo, seis modos);
- eventos de entrada/saída de membros com embed e canal configuráveis;
- persistência em MongoDB + banco relacional, com JSON como reserva;
- operação moderna: CI/CD, Docker, monitoramento e qualidade (SonarQube).

Objetivos arquiteturais, nesta ordem: **segurança** (segredos fora do código,
permissões mínimas), **simplicidade operável** por uma equipe pequena,
**evolução incremental** sem reescrita (novos módulos entram pelas bordas) e
**testabilidade** sem rede nem token real.

### 1.1 As 3 peças da Sophia (decisão do Sr. Cléo, 16/12/2026)

A Sophia é composta de **3 peças**, com fronteiras claras. Nenhuma peça
roda na máquina local do Sr. Cléo: tudo na AWS (decisão anterior), e o
bot, em especial, fica **fora da máquina local**.

| Peça | O que é | Responsabilidade | Estado honesto |
|---|---|---|---|
| **1. Client / bot Discord** | O bot Sophia no Discord (Gateway + comandos) | Presença, comandos prefixo/slash, menções, cargos por reação/botão, eventos de entrada/saída, embeds, automoderação | **Implementado** na `develop` (v0.8.1); tst/hml no gateway AWS; bot offline na noite de 16/12 aguardando republicação/validação |
| **2. Server / SaaS** | Back-end Python + painel web (Dash.Sophia) multi-servidor | SSO Discord, sessão rolante de 7 dias, RBAC por `guild_id`, configuração por servidor, módulos do painel, API do front, persistência | **Implementado** na `develop`; DEV/tst/hml no gateway AWS; produção blue/green desligada até GMUD + Michel + Sr. Cléo |
| **3. Portal e-commerce** | Loja/portal comercial da Sophia | Catálogo de planos (Premium Básico R$ 34,99 / Completo R$ 59,99), ordem de compra/OS, pagamento, token por OS/campanha, inadimplência | **Desenho/plano** (§5.5): landing e preços existem no front; checkout, provedor de pagamento e persistência comercial ainda não implementados |

Regras de fronteira:

- O **client/bot** não guarda regra comercial: consome configuração e
  permissões do **server/SaaS**; sem token válido, o server revoga o
  acesso ao painel (§5.5), sem apagar dados do cliente.
- O **portal e-commerce** vende e emite; quem autoriza o uso é o
  **server/SaaS** (gerenciador de tokens, §5.5). Pagamento confirmado no
  portal vira assinatura/token no server; inadimplência revoga no server.
- O **server/SaaS** é a fonte única de verdade de cliente, ID Discord,
  ordem de compra/OS, campanha e confirmação de pagamento (§5.5).
- Gateway AWS é a borda única entre client/portal e server (§5.5): TLS,
  roteamento, rate limit e validação barata, sem regra de negócio.

#### Mapa mental

```mermaid
mindmap
  root((Sophia))
    Client / bot Discord
      Gateway e presença
      Comandos prefixo e slash
      Cargos por reação e botão
      Entrada e saída de membros
      Embeds e automoderação
    Server / SaaS
      Painel Dash.Sophia
      SSO Discord e sessão 7 dias
      RBAC por guild_id
      Módulos do painel
      API do front
      Persistência Mongo e relacional
    Portal e-commerce
      Planos Premium
      Ordem de compra e OS
      Pagamento e confirmação
      Token por OS e campanha
      Inadimplência e revogação
    Transversal
      Gateway AWS
      Tokens e revogação
      Pipelines dev tst hml prd blue green
      Observabilidade e auditoria
```

#### Diagrama de componentes (UML)

```mermaid
flowchart TB
    subgraph CLIENT[Peça 1 - Client / bot Discord]
        BOT[Bot Gateway]
        CMD[Comandos e eventos]
    end
    subgraph SERVER[Peça 2 - Server / SaaS]
        PAINEL[Painel Dash.Sophia]
        API[API Python]
        TOK[Gerenciador de tokens]
        DB[(Persistência)]
    end
    subgraph PORTAL[Peça 3 - Portal e-commerce]
        LOJA[Catálogo e checkout]
        PAG[Pagamento e webhooks]
    end
    GW[Gateway AWS - borda]
    DISCORD[(Discord)]
    CLIENTE[Cliente / administrador]

    CLIENTE --> LOJA
    CLIENTE --> PAINEL
    LOJA --> PAG
    PAG -->|confirmação assinada| GW
    BOT <--> DISCORD
    BOT --> GW
    PAINEL --> GW
    GW --> API
    API --> TOK
    API --> DB
    CMD --> BOT
```

#### Diagrama de classes (UML, conceitual)

```mermaid
classDiagram
    class Cliente {
        +id
        +discord_user_id
    }
    class ServidorDiscord {
        +guild_id
    }
    class Assinatura {
        +plano
        +status
    }
    class OrdemCompra {
        +id
        +status
    }
    class Token {
        +hash
        +expira_em
        +revogado_em
    }
    class Campanha {
        +id
        +validade_dias
    }
    Cliente "1" --> "*" ServidorDiscord
    Cliente "1" --> "*" Assinatura
    Cliente "1" --> "*" OrdemCompra
    Assinatura "1" --> "*" Token
    OrdemCompra "1" --> "*" Token
    Campanha "1" --> "*" Token
```

#### Sequência: compra até o uso

```mermaid
sequenceDiagram
    participant C as Cliente
    participant P as Portal e-commerce
    participant S as Server / SaaS
    participant B as Client / bot Discord
    C->>P: escolhe plano e paga
    P->>S: webhook de confirmação assinado
    S->>S: cria assinatura e token
    C->>S: login SSO Discord no painel
    S-->>C: painel liberado por guild_id
    B->>S: lê configuração do servidor
    S-->>B: módulos e permissões vigentes
```

## 2. Contexto do sistema

Atores e sistemas externos:

| Ator / sistema | Interação |
|---|---|
| Membro do servidor | Usa comandos, botões e reações; recebe boas-vindas/despedida |
| Administrador do servidor | Convida a Sophia, configura pelo painel web |
| Equipe MabGeek | Opera a VM, aprova PRs, define prioridades (Trello/Slack) |
| Discord (REST v10 + Gateway) | Plataforma do bot: eventos, mensagens, cargos, OAuth2 |
| MongoDB | Documentos: config por servidor, painéis de reação |
| PostgreSQL / SQLite | Relacional: dados tabulares (button roles) |
| Dropbox (opcional) | Destino do arquivo do MVP somente leitura |
| GitHub | Código, PRs, CI (Actions), artefato de baseline |
| SonarQube/SonarCloud (opcional) | Análise de qualidade no CI |
| Prometheus/Grafana | Métricas, dashboards e alertas |
| AWS (gateway/borda) | **Planejado (§5.5):** entrada única entre client e server, TLS, roteamento, rate limit e validação de token na borda |
| Provedor de pagamento | **Planejado (§5.5):** cobrança do plano mensal, webhooks de confirmação/inadimplência; provedor ainda não escolhido |

```mermaid
flowchart LR
    MEMBRO[Membro do servidor]
    ADMIN[Administrador do servidor]
    EQUIPE[Equipe MabGeek]

    subgraph SOPHIA[Sophia]
        BOT[Bot Gateway]
        PAINEL[Painel web + SSO]
        CLI[CLI / MVP somente leitura]
        EMBEDS[Gerador de embeds]
    end

    DISCORD[(Discord<br/>REST v10 + Gateway + OAuth2)]
    MONGO[(MongoDB)]
    SQL[(PostgreSQL / SQLite)]
    DROPBOX[(Dropbox)]
    GITHUB[GitHub<br/>código + CI]
    OBS[Prometheus / Grafana]

    MEMBRO -->|comandos, botões, reações| DISCORD
    ADMIN -->|login Discord, configuração| PAINEL
    ADMIN -->|convite OAuth2| DISCORD
    EQUIPE -->|operação, PRs| GITHUB
    BOT <-->|eventos e ações| DISCORD
    PAINEL <-->|OAuth2 + REST| DISCORD
    CLI -->|somente leitura, JSON| DISCORD
    EMBEDS -->|webhook| DISCORD
    BOT --> MONGO
    BOT --> SQL
    PAINEL --> MONGO
    PAINEL --> SQL
    CLI -.->|arquivo organizado| DROPBOX
    PAINEL -.->|/metrics, /healthz| OBS
```

### Casos de uso principais

```mermaid
flowchart LR
    ADMIN((Administrador))
    MEMBRO((Membro))
    EQUIPE((Equipe MabGeek))

    UC1([Convidar a Sophia para o servidor])
    UC2([Configurar servidor no painel])
    UC3([Publicar painel de cargos por reação])
    UC4([Definir canal e embed de boas-vindas/despedida])
    UC5([Usar comandos e menções])
    UC6([Escolher cargo por botão ou reação])
    UC7([Montar e publicar embed])
    UC8([Recuperar mensagens e anexos - MVP])
    UC9([Atualizar e monitorar a operação])

    ADMIN --- UC1
    ADMIN --- UC2
    ADMIN --- UC3
    ADMIN --- UC4
    MEMBRO --- UC5
    MEMBRO --- UC6
    MEMBRO --- UC7
    EQUIPE --- UC7
    EQUIPE --- UC8
    EQUIPE --- UC9
```

## 3. Requisitos arquiteturais

### 3.1 Funcionais (resumo)

Bot multi-servidor com configuração isolada por guild; painel restrito a
donos/administradores de servidores onde a Sophia está presente; cargos por
botão e por reação com modos; boas-vindas/despedida configuráveis; embeds
ricos; recuperação somente leitura de conteúdo; convite com permissões
mínimas (sem `Administrator`).

### 3.2 Não funcionais

| Atributo | Como a arquitetura responde hoje |
|---|---|
| Segurança | Segredos só por ambiente; sessão persistente no servidor (rolante, 7 dias) com cookie assinado HttpOnly; CSRF nas mutações; permissões mínimas no convite; varredura de segredos no CI |
| Disponibilidade | Processo único com restart automático (systemd/Docker `unless-stopped`); fallback de intent de membros; JSON local se bancos não configurados |
| Testabilidade | Domínio puro + transporte falso; suíte sem rede/token |
| Manutenibilidade | Camadas Ports & Adapters, módulos pequenos, docs no mesmo PR, Git Flow |
| Observabilidade | Logs, `/healthz`, `/metrics` Prometheus e alertas |
| Portabilidade | Python 3.12, stdlib no núcleo, Docker Compose, VM ou nuvem |
| Escalabilidade | Ver seção 9 (Scale Cube X/Y/Z) — Y bom, X limitado hoje |

### 3.3 Restrições

- Stack oficial MabGeek: Python no back-end, TypeScript no front-end.
- Um único repositório oficial: `mabgeek/sophia-assistente-mabgeek`.
- Intents privilegiadas do Discord (Message Content, Server Members)
  exigem ativação no Developer Portal e revisão em escala.
- Equipe pequena: nada de microserviços ou infraestrutura que exija plantão
  dedicado sem necessidade comprovada.

## 4. Estilo arquitetural

**Monólito modular** com **Ports & Adapters** (arquitetura hexagonal) e
camadas explícitas. Dois processos executáveis compartilham o mesmo código e
a mesma persistência: o **bot** (Gateway, orientado a eventos) e o **painel**
(HTTP, requisição/resposta). A CLI e o gerador de embeds são superfícies
adicionais sobre o mesmo domínio.

```mermaid
flowchart TB
    subgraph ADAPTADORES_ENTRADA[Adaptadores de entrada]
        GW[Gateway discord.py<br/>bot/adapter.py]
        HTTP[HTTP stdlib<br/>panel/server.py + app.py]
        CLI2[CLI<br/>cli.py]
        WEB[Gerador de embeds<br/>embed-generator/index.html]
    end

    subgraph APLICACAO[Serviços de aplicação]
        SVC1[SophiaBotService]
        SVC2[PanelService / SsoService]
        SVC3[GuildConfigService]
        SVC4[ReactionRoleService / RoleToggleService]
        SVC5[ReadonlySyncService]
    end

    subgraph DOMINIO[Domínio puro]
        DOM[GuildConfig · ReactionRolePanel<br/>MemberEvent · RoleBinding · DTOs]
    end

    subgraph PORTAS[Portas - Protocols]
        P1[GuildConfigRepository]
        P2[ReactionRoleRepository]
        P3[RoleBindingRepository]
        P4[StoragePort - MVP]
    end

    subgraph ADAPTADORES_SAIDA[Adaptadores de saída]
        REST[DiscordClient REST v10<br/>client.py]
        MONGOA[Mongo repositories]
        SQLA[SQL repositories]
        JSONA[JSON repositories]
        DROP[LocalStorage / DropboxStorage]
    end

    ADAPTADORES_ENTRADA --> APLICACAO
    APLICACAO --> DOMINIO
    APLICACAO --> PORTAS
    PORTAS -. implementadas por .-> ADAPTADORES_SAIDA
    APLICACAO --> REST
```

Regras das camadas:

1. **Domínio não conhece Discord, HTTP nem banco.** Entidades e regras puras
   (modos de reaction role, decisão de boas-vindas, validação de config)
   são testáveis isoladas.
2. **Serviços orquestram** casos de uso e dependem de portas (`Protocol`),
   nunca de implementações concretas.
3. **Adaptadores traduzem** o mundo externo (eventos do Gateway, HTTP,
   documentos Mongo, linhas SQL, JSON) para o domínio.
4. **Configuração só por ambiente**; fábricas (`bot/storage.py`) montam os
   adaptadores na borda (composition root em CLI/bot/painel).
5. **JSON é o contrato** entre CLI, painel, front-end TypeScript e docs
   ([api.md](api.md) + [openapi.yaml](openapi.yaml)).

Padrões em uso: Repository, Service Layer, Adapter, DTO, Factory
(`StorageConfig`/fábrica de repositories), Strategy (modos de reaction role
e backends de persistência), Observer (eventos do Gateway), injeção de
dependência manual e Value Objects (`EmojiRef`, `GuildConfig`).

## 5. Módulos

| Módulo | Onde | Responsabilidade |
|---|---|---|
| Cliente REST + CLI | `client.py`, `cli.py` | API v10 somente leitura, comandos com saída JSON, `invite-url`, `bot`, `panel`, `sync` |
| Bot Gateway | `bot/adapter.py`, `bot/service.py`, `bot/domain.py` | Presença, `!ping`/`!status`/`!help`, menções, entrada/saída de guilds |
| Config por servidor | `bot/guilds.py` | `GuildConfig`, prefixo, toggles, boas-vindas/despedida, serviço e repositories |
| Button roles | `bot/roles.py` | Vínculos `sophia:role:<slug>`, toggle de cargo por clique |
| Reaction roles | `bot/reaction_roles.py` | Painéis emoji → cargo, seis modos, eventos raw de reação |
| Eventos de membros | `bot/member_events.py` | Decisão/embed de entrada e saída, variáveis, fallback de intent |
| Convite | `bot/invite.py` | URL OAuth2 com permissões mínimas e explicação de cada uma |
| Persistência | `bot/storage.py` | Fábrica Mongo/SQL/JSON/hybrid por ambiente |
| SSO Discord | `sso/` | OAuth2 `identify`+`guilds` (nunca `bot`), refresh token, sessão assinada |
| Painel web | `panel/` | GUI pt-BR, API JSON, sessão persistente/rolante, breadcrumb, estado/preferências por usuário, autorização por servidor, CSRF, `/healthz`, `/metrics` |
| MVP somente leitura | `mvp/` | `sync`: mensagens/anexos → arquivo organizado/Dropbox com manifest |
| Gerador de embeds | `embed-generator/` | Builder visual, preview, webhook, templates, agendamento local, Components V2 |
| Front-end de tipos | `frontend/` | Tipos TypeScript espelhando JSON/API |
| Deploy | `deploy/`, `Dockerfile`, `docker-compose*.yml` | systemd, update automático, Docker, monitoramento |
| CI/qualidade | `deploy/github-actions-ci.yml`, `sonar-project.properties` | Testes, varredura de segredos, baseline, SonarQube opcional |

### 5.1 Bot Gateway

Processo persistente via `discord.py` (dependência opcional `[bot]`; o
núcleo continua stdlib). Intents mínimas: `guilds`, `guild_messages`,
`guild_reactions` e as privilegiadas `message_content` e `members`
(configuráveis). Se a Server Members Intent estiver desligada no portal, o
bot sobe sem os eventos de membros e avisa no log — degradação graciosa em
vez de falha total. Ignora outros bots, respeita hierarquia de cargos e
permissões antes de atribuir/remover cargos.

### 5.2 Painel web e SSO

Servidor HTTP da stdlib, roteamento puro e testável sem sockets. Login é o
OAuth2 do próprio Discord (a MabGeek nunca vê senha do usuário): escopos
`identify`+`guilds` — **nunca `bot`** (convite é fluxo separado), `state`
anti-CSRF assinado e cookie de sessão `HttpOnly`/`SameSite=Lax`/`Secure`
(exceto localhost). O painel lista apenas servidores onde o usuário é
dono/administrador/tem Gerenciar Servidor **e** a Sophia está presente;
edição exige as duas condições (senão 403). Mutações exigem `X-CSRF-Token`.

#### Especificação — autenticação, sessão persistente, breadcrumb e estado

**Autenticação (SSO Discord).** `GET /auth/discord/login` redireciona ao
Discord com `state` assinado; o callback valida o `state`, troca o `code`
no back-end (Client Secret só no servidor), lê `/users/@me` e abre a
sessão. A configuração recusa qualquer escopo fora de `identify`/`guilds`
e exige `identify`; resposta de token com escopo fora disso também é
recusada, inclusive no refresh.

**Sessão persistente no servidor.** O estado autoritativo fica no backend
configurado (`panel_sessions` em MongoDB/relacional ou seção do
`registry.json` no fallback), não na memória do processo: reiniciar o
painel **não desloga** o usuário. O cookie assinado carrega só usuário,
`iat`/`exp` e `sid`; a chave do registro é o hash HMAC do `session_id` e
access/refresh token do Discord são gravados **criptografados**
(encrypt-then-MAC, chaves derivadas de `SOPHIA_SESSION_SECRET`, contexto
amarrado à sessão) — nunca em texto puro, nunca no navegador/log. O token
CSRF é derivado da sessão+segredo (só o hash é conferido), igual após
reinícios. Novo login revoga a sessão anterior do navegador; logout e
expiração apagam só o registro da sessão.

**Validade rolante de 7 dias.** Cada uso válido rola `expires_at` para
`agora + 7 dias` (`SOPHIA_SESSION_TTL_SECONDS`, padrão 604800) e renova o
cookie junto, mantendo o usuário logado por todo o tempo útil de uso. O
access token do Discord expira antes: vencido, o back-end usa o refresh
token guardado para renovar access/refresh sem novo login. Refresh
revogado/expirado encerra a sessão (`401`); falha transitória do Discord
(429/5xx) responde `502` e preserva a sessão. Sete dias sem uso expiram a
sessão: o acesso cai, mas configurações, cadastros e estado do usuário
**não** são apagados.

**Gerenciamento de sessões.** O usuário lista suas sessões ativas
(dispositivos, com rótulo grosseiro de navegador/sistema, criação, último
uso e expiração rolante), revoga uma sessão ou encerra todas (mantendo ou
não a atual) por `GET|DELETE|POST /api/frontend/sessions...`, sempre com
CSRF nas escritas e só sobre as próprias sessões (referência opaca; de
outra pessoa é `404`). O time com `users.manage` revoga sessões de um
usuário por `/api/admin/sessions`. IP nunca é gravado puro (só hash) e
toda revogação é auditada. O bootstrap expõe o contrato completo
(bootstrap/estado/sessões) para o front consumir sem estado paralelo no
cliente.

**Breadcrumb.** O back-end expõe a trilha de navegação pronta para o front
renderizar — `Início > Painel de controle > <servidor> > <módulo>` — no
bootstrap, no detalhe do servidor e no envelope de cada módulo. Cada item
traz `id`, `label`, `path` (rota do front), `current` e, quando aplicável,
`guild_id`/`module_id`. O front não monta a regra da trilha.

**Estado e preferências por usuário.** Servidor selecionado, servidores
favoritos (`favorite_guild_ids`, até 100, só administrados pelo usuário),
módulo atual,
breadcrumb e preferências (tema `system`/`light`/`dark`; idioma
`pt-BR`/`en-US`/`es-ES`) persistem no servidor em `panel_states`, chaveado
por usuário e **separado da sessão**: sobrevivem a reinício, logout e
expiração do token, e são restaurados no `GET /api/frontend/bootstrap`
(ou `GET /api/frontend/state`). `PUT /api/frontend/state` (CSRF) valida
módulo/tema/idioma e o RBAC por `guild_id` do servidor selecionado; navegar
num módulo/detalhe de servidor também registra a posição atual. Se o
servidor guardado não estiver mais acessível, a seleção é mantida salva,
mas o breadcrumb volta ao painel sem expor nome de servidor sem acesso.

**Persistência e perda do não salvo (regra do Dohko).** O servidor é a
fonte da verdade: só persiste o que foi salvo explicitamente via API
(configuração, estado/preferências). Se o cliente perder a sessão
(expiração, logout, refresh revogado), **dados não salvos são perdidos** —
não existe rascunho local recuperável e o front não deve guardar sessão,
estado ou formulário em `localStorage`/`sessionStorage`. Ao voltar, o
front descarta a edição não salva e recarrega bootstrap/estado/dados do
servidor. O contrato expõe isso em `persistence`
(`source: "server"`, `unsaved_changes_persisted: false`,
`local_draft_recovery: false`).

Contrato detalhado: [backend-frontend.md](backend-frontend.md),
[api.md](api.md) §2 e [openapi.yaml](openapi.yaml). Testes:
`tests/test_persistent_session.py`.

### 5.3 Gerador de embeds

Página autocontida (sem dependências externas) com builder, preview ao vivo,
validação dos limites do Discord, import/export JSON, envio por webhook,
templates com variáveis, agendamento **local** (página aberta) e Components
V2. Botões/menus interativos exigem publicação pelo bot; botões de link
funcionam por webhook. Editor visual dentro do painel e slash commands são
planejados (fase 4), assim como postar embed em canal selecionado pelo
painel/comando (cards criados, ainda não implementados).

### 5.4 Persistência

Agregados — config por servidor, painéis de reaction role, vínculos de
button role, cadastros/RBAC, sessões persistentes (`panel_sessions`) e
estado/preferências do usuário (`panel_states`) — atrás de repositories
com quatro backends intercambiáveis:

| Backend | Quando | Observação |
|---|---|---|
| `json` | Padrão sem URIs | Arquivos locais compartilhados bot ↔ painel (mesma máquina/pasta) |
| `mongodb` | `SOPHIA_MONGODB_URI` | Documentos flexíveis por guild/painel |
| `sql` | `SOPHIA_DATABASE_URL` | SQLite (stdlib) ou PostgreSQL (`psycopg` opcional) |
| `hybrid` | As duas URIs | Documentos no MongoDB, button roles no relacional |

Drivers são dependências opcionais com import preguiçoso; URIs nunca vão para
log. O MER definitivo e o SGBD oficial serão definidos por Cléo Gomes e
Michel Piroutek (card no Trello) — a camada de ports existe justamente para
essa decisão não exigir reescrita. Detalhes em [database.md](database.md).

### 5.5 Gateway AWS, gerenciador de tokens e persistência comercial (desenho)

Pedido do Paulo no Slack em 16/12/2026, registrado aqui como **desenho de
arquitetura** para conferência das regras de negócio pelo Michel. Esta seção
**não** afirma implementação: a tabela abaixo separa o que já existe do que
é plano, e nada do plano entra em produção sem card, história validada,
testes e os gates já definidos (GMUD aprovado para produção).

| Peça | Estado em 16/12/2026 |
|---|---|
| Sessão do painel persistente e rolante de 7 dias, com revogação por dispositivo/time | **Implementado** (PR nº 33 e nº 36; §5.2) |
| Modelo empresa/categoria/menu/funcionalidade/subfuncionalidade ligado à entidade token, validade rolante de 7 dias | **Preparado local, sem push** (cópia `sophia-token-hoje`, 136 testes locais; emissão pela administração, sem cadastro público) |
| Gateway AWS entre client e server | **Desenho/plano** — hoje o painel é servido direto pelo processo atrás do proxy do ambiente (Caddy); não há API Gateway gerenciado |
| Gerenciador de token rolante com expiração (serviço próprio) | **Desenho/plano** — hoje a rolagem vive na sessão do painel (§5.2); o gerenciador unifica sessão, token comercial, OS e campanha |
| Token por OS (ordem de serviço) e por campanha, 7 dias, com revogação | **Desenho/plano** |
| Revogação do painel por inadimplência do plano mensal | **Desenho/plano** — não há cobrança nem assinatura ativa no código (`subscription: null`) |
| Persistência comercial (cliente, ID Discord, ordem de compra, OS, confirmação de pagamento) | **Desenho/plano** — MER/SGBD definitivo ainda a definir (Cléo Gomes + Michel) |

#### 5.5.1 Gateway AWS entre client e server (planejado)

Toda chamada do client (front-end web e integrações futuras) entra por um
gateway na AWS antes de chegar ao server (painel/API e, quando aplicável,
serviços internos). O bot continua falando com o Discord pelo Gateway do
Discord — são gateways diferentes: o da AWS é a borda HTTP da Sophia.

Responsabilidades desenhadas para a borda:

- **TLS e domínio** por ambiente (dev/tst/hml/produção blue/green, ver
  [ambientes-urls.md](ambientes-urls.md) e [pipelines.md](pipelines.md));
  produção só atrás do gate de deploy e do GMUD aprovado.
- **Roteamento** front estático × API do painel, sem expor porta interna
  do processo; healthcheck do ambiente antes de receber tráfego (blue/green
  já desenhado nas pipelines).
- **Validação barata na borda**: tamanho de corpo, rate limit por IP/cliente,
  cabeçalhos de segurança e rejeição de requisição sem sessão/token válido
  quando a rota exige — a autorização fina (RBAC por `guild_id`, perfil,
  permissão, plano) continua no server, que é a fonte da verdade.
- **Correlação e auditoria**: `request_id` propagado ao server e ao log,
  sem registrar token, cookie ou segredo.
- **Sem regra de negócio na borda**: preço, plano, inadimplência, escopo de
  token e permissão são decididos no server/gerenciador de tokens; o gateway
  só transporta e protege. Isso mantém o monólito modular (ADR-01) e evita
  regra duplicada entre borda e aplicação.

A escolha do produto AWS (API Gateway, ALB + Caddy/Nginx, CloudFront ou
combinação) é decisão de infraestrutura do Paulo com o Sr. Cléo, registrada
em ADR quando fechada; o desenho acima vale para qualquer uma delas porque
as fronteiras são as mesmas.

```mermaid
flowchart LR
    CLIENT[Client - front web / integracoes]
    subgraph AWS[AWS - borda planejada]
        GW[Gateway AWS<br/>TLS, roteamento, rate limit,<br/>validacao barata, request_id]
    end
    subgraph SERVER[Server Sophia]
        API[Painel / API<br/>RBAC por guild_id, CSRF]
        TOK[Gerenciador de tokens<br/>rolante, expiracao, revogacao]
        COM[Comercial<br/>cliente, ordem de compra, OS,<br/>assinatura, pagamento]
        BOT[Bot Gateway Discord]
    end
    DB[(Persistencia<br/>Mongo / relacional)]
    DISCORD[(Discord)]
    PAY[(Provedor de pagamento<br/>planejado)]

    CLIENT -->|HTTPS| GW
    GW --> API
    API --> TOK
    API --> COM
    TOK --> DB
    COM --> DB
    API --> DB
    BOT <--> DISCORD
    PAY -.->|webhook assinado:<br/>confirmacao / inadimplencia| GW
    GW -.-> COM
```

#### 5.5.2 Gerenciador de token rolante com expiração (desenho)

Um único componente de domínio emite, valida, rola, expira e revoga tokens,
para a regra de 7 dias não ficar espalhada entre sessão, painel e comercial.
Ele generaliza o que a sessão do painel já faz (§5.2) e o modelo
empresa/token preparado localmente:

- **Tipos de token** (mesma mecânica, escopos diferentes): sessão do painel
  (implementado), acesso comercial da empresa/cliente (preparado local),
  token de OS e token de campanha (desenho, §5.5.3).
- **Validade rolante de 7 dias**: cada uso válido rola `expires_at` para
  `agora + 7 dias`, salvo token com prazo fixo de campanha/OS quando a regra
  do Michel disser o contrário; 7 dias sem uso expiram e o acesso cai **sem
  apagar** configurações, cadastros ou histórico.
- **Revogação imediata e auditada**: revogar invalida o token na próxima
  validação (não espera expirar), registra quem revogou, quando e o motivo
  (logout, dispositivo perdido, fim de OS/campanha, inadimplência, decisão
  da administração) e nunca apaga o registro — revogado/expirado é estado,
  não exclusão.
- **Segredo só como hash**: o valor do token aparece uma única vez na
  emissão para quem vai usá-lo; no banco fica só o hash (como já é feito com
  `session_id`/CSRF), e token nunca vai para log, URL, card ou chat.
- **Escopo mínimo**: cada token carrega dono (usuário/empresa), `guild_id`
  quando aplicável, perfil/permissões ou finalidade (OS/campanha) e origem;
  validar é conferir existência, estado (ativo/expirado/revogado), escopo e
  prazo — nessa ordem, com erro genérico para fora e motivo detalhado só na
  auditoria interna.
- **Keycloak continua só referência** de modelo; a matriz de acesso é
  própria e o SSO segue sendo o Discord (`identify`/`guilds`, nunca `bot`
  no login).

#### 5.5.3 Token por OS e por campanha — 7 dias, com revogação (desenho)

- **Token de OS (ordem de serviço)**: emitido ao abrir/assumir uma OS,
  amarrado à OS, ao cliente/empresa e ao responsável; dá acesso só ao
  escopo daquela OS (acompanhar, anexar, aprovar o que a história definir),
  vale 7 dias rolantes enquanto a OS estiver ativa e é **revogado** ao
  concluir/cancelar a OS ou por decisão da administração. OS nova, token
  novo — token de OS não vira acesso permanente ao painel.
- **Token de campanha**: emitido para uma campanha (ex.: teste assistido,
  ação comercial, onboarding guiado), amarrado à campanha e ao cliente/
  servidor convidado, com o escopo da campanha e validade de 7 dias;
  encerrada a campanha ou revogado pela administração, o acesso cai na
  hora, mantendo configurações e registros para uma eventual conversão em
  plano. Renovação de campanha é emissão nova auditada, não prorrogação
  silenciosa infinita.
- **Regras a conferir com o Michel** antes de implementar: quem pode emitir
  cada tipo, se OS/campanha rolam ou têm prazo fixo de 7 dias, o que cada
  escopo enxerga no painel, e o que acontece com dados criados sob token de
  campanha quando ele expira.

#### 5.5.4 Inadimplência do plano mensal revoga o painel (desenho)

Fluxo desenhado para quando houver cobrança (hoje não há assinatura ativa):

1. O provedor de pagamento confirma ou recusa a mensalidade e avisa por
   **webhook assinado**; o server valida a assinatura, deduplica o evento
   (idempotência por ID do evento) e grava a confirmação (§5.5.5) antes de
   mudar qualquer acesso.
2. Pagamento confirmado mantém/renova a assinatura e o token comercial
   segue rolando normalmente.
3. Inadimplência (recusa/vencimento sem pagamento) marca a assinatura como
   inadimplente e **revoga o acesso ao painel** pelo gerenciador de tokens:
   sessões e token comercial daquele cliente deixam de validar, com motivo
   `inadimplencia` na auditoria. Configurações, dados do servidor e
   histórico **não são apagados** — é bloqueio de acesso, não exclusão.
4. Regularizado o pagamento, nova confirmação reativa a assinatura e o
   acesso volta (nova emissão/rolagem de token), sem recadastro.
5. Carência, avisos prévios, prazo para regularizar e o que o bot faz no
   servidor durante a inadimplência (seguir, limitar ou pausar) são regra
   de negócio para o Michel/Sr. Cléo fecharem; o desenho suporta qualquer
   prazo porque o gatilho é o estado da assinatura, não uma data fixa no
   código. A tabela oficial é Premium Básico R$ 34,99/mês e Completo
   R$ 59,99/mês (Sr. Cléo, 2026-12-16; especificação técnica §13);
   limites por plano seguem em aberto.

```mermaid
sequenceDiagram
    participant Pay as Provedor de pagamento
    participant GW as Gateway AWS
    participant Com as Comercial (server)
    participant Tok as Gerenciador de tokens
    participant DB as Persistencia

    Pay->>GW: webhook assinado (confirmacao ou recusa)
    GW->>Com: evento + request_id
    Com->>Com: valida assinatura e deduplica evento
    Com->>DB: grava confirmacao de pagamento / inadimplencia
    alt pagamento confirmado
        Com->>Tok: mantem/renova token comercial
    else inadimplente
        Com->>Tok: revoga sessoes e token do cliente (motivo inadimplencia)
        Tok->>DB: estado revogado + auditoria (sem apagar dados)
    end
```

#### 5.5.5 Persistência confiável dos dados comerciais (desenho)

Registros que precisam sobreviver a restart, troca de ambiente e revogação,
gravados no backend oficial (MongoDB/relacional conforme o MER definitivo),
nunca só em memória, arquivo local de uma máquina ou estado do client:

| Registro | Campos mínimos desenhados | Observação |
|---|---|---|
| Cliente/empresa | ID interno, nome, documento quando aplicável, contato, estado (ativo/inadimplente/cancelado), criado em | Dono de assinatura, ordens e tokens comerciais |
| Identidade Discord | ID Discord do usuário, `guild_id` dos servidores, vínculo com cliente/usuário, escopos do SSO | ID é snowflake como texto; nunca guardar senha; access/refresh só criptografados como na sessão |
| Ordem de compra | ID, cliente, plano/item, valor e moeda, estado, criada em, origem (painel/campanha/OS) | Valor congelado na ordem; mudança de preço não reescreve ordem antiga |
| OS (ordem de serviço) | ID, cliente, ordem de compra quando houver, responsável, estado, abertura/conclusão, token vinculado | Token de OS referencia a OS; concluir a OS revoga o token |
| Campanha | ID, nome, janela, cliente/servidor convidado, estado, token vinculado | Encerrar a campanha revoga os tokens dela |
| Assinatura | cliente, plano, ciclo mensal, próximo vencimento, estado (ativa/inadimplente/cancelada) | É o estado que dispara a revogação do §5.5.4 |
| Confirmação de pagamento | ID do evento do provedor, ordem/assinatura, valor, estado (confirmado/recusado/estornado), recebido em, payload mínimo | Idempotente por ID do evento; webhook repetido não duplica nem reativa duas vezes |
| Token | hash, tipo, dono, escopo, emitido/expira/revogado em, motivo da revogação | Valor puro nunca persistido nem logado |
| Auditoria | ator, ação, alvo, motivo, `request_id`, quando | Emissão/revogação/inadimplência sempre auditadas |

Confiabilidade desenhada: escrita transacional (ou equivalente) entre
confirmação de pagamento, estado da assinatura e revogação/reativação de
token — ou tudo grava, ou nada muda; backup e restauração testados antes de
cobrar de verdade; retenção e base legal (LGPD) definidos com o Michel/
Sr. Cléo; dado comercial nunca é apagado por expiração ou revogação de
token. Enquanto o MER/SGBD oficial não fecha, o desenho usa os ports de
repository existentes (§5.4) para não travar a decisão.

**Perguntas abertas desta seção (dono: Michel, regras de negócio; Paulo,
borda AWS; Sr. Cléo, produto):** produto do gateway AWS e limites de rate;
quem emite token de OS/campanha e o escopo exato de cada um; prazo fixo ou
rolante nos 7 dias de OS/campanha; carência e avisos de inadimplência e
comportamento do bot no servidor inadimplente; provedor de pagamento e
campos fiscais da ordem de compra; retenção/LGPD dos registros comerciais.

## 6. Diagramas UML

### 6.1 Componentes

```mermaid
flowchart LR
    subgraph PROCESSO_BOT[Processo bot]
        ADAPTER[Gateway Adapter]
        BOTSVC[SophiaBotService]
        RRSVC[ReactionRoleService]
        MEMEV[Member Events]
    end

    subgraph PROCESSO_PAINEL[Processo painel]
        PANELAPP[PanelApp - rotas]
        PANELSVC[PanelService]
        SSOSVC[SsoService]
        GUI[GUI estatica pt-BR]
    end

    subgraph COMPARTILHADO[Compartilhado]
        GUILD[GuildConfigService]
        REPOS[Repositories - ports]
        CLIENT[DiscordClient REST]
    end

    DISCORD[(Discord)]
    DB[(MongoDB / SQL / JSON)]

    ADAPTER --> BOTSVC
    ADAPTER --> RRSVC
    ADAPTER --> MEMEV
    BOTSVC --> GUILD
    RRSVC --> REPOS
    MEMEV --> GUILD
    GUI --> PANELAPP
    PANELAPP --> PANELSVC
    PANELAPP --> SSOSVC
    PANELSVC --> GUILD
    PANELSVC --> REPOS
    PANELSVC --> CLIENT
    SSOSVC --> CLIENT
    GUILD --> REPOS
    REPOS --> DB
    ADAPTER <--> DISCORD
    CLIENT <--> DISCORD
```

### 6.2 Classes principais (domínio e portas)

```mermaid
classDiagram
    class GuildConfig {
        +int guild_id
        +str prefix
        +bool commands_enabled
        +bool reaction_roles_enabled
        +welcome_channel_id
        +farewell_channel_id
        +to_dict()
        +from_dict()
    }
    class GuildConfigRepository {
        <<interface>>
        +get(guild_id)
        +save(config)
        +list_all()
    }
    class GuildConfigService {
        +get_or_create(guild_id)
        +on_guild_join(guild_id)
        +on_guild_remove(guild_id)
        +set_prefix(guild_id, prefix)
    }
    class ReactionRolePanel {
        +str panel_id
        +int guild_id
        +int channel_id
        +message_id
        +ReactionRoleMode mode
        +pairs
    }
    class ReactionRolePair {
        +EmojiRef emoji
        +int role_id
    }
    class ReactionRoleMode {
        <<enumeration>>
        NORMAL
        UNIQUE
        BINDING
        VERIFY
        DROP
        REVERSED
    }
    class ReactionRoleRepository {
        <<interface>>
        +get(panel_id)
        +save(panel)
        +delete(panel_id)
        +find_by_message(guild_id, channel_id, message_id)
    }
    class ReactionRoleService {
        +on_reaction_add(event)
        +on_reaction_remove(event)
    }
    class RoleBinding {
        +str custom_id
        +int guild_id
        +int role_id
    }
    class RoleBindingRepository {
        <<interface>>
        +get(custom_id)
        +save(binding)
        +list_all()
    }
    class RoleToggleService {
        +toggle(custom_id, member)
    }
    class MemberEvent {
        +MemberEventKind kind
        +int guild_id
        +member
    }
    class StorageConfig {
        +str backend
        +from_env()
        +safe_summary()
    }
    class Repositories {
        +guild_configs
        +reaction_roles
        +role_bindings
    }
    class PanelService {
        +list_guilds(user)
        +update_config(user, guild_id, data)
        +publish_reaction_panel(user, guild_id, panel_id)
    }
    class SsoService {
        +start_login()
        +finish_login(code, state)
        +current_user(session)
    }
    class DiscordClient {
        +list_guilds()
        +list_channels(guild_id)
        +send_message(channel_id, payload)
    }

    GuildConfigService --> GuildConfigRepository
    GuildConfigRepository ..> GuildConfig
    ReactionRolePanel "1" *-- "1..20" ReactionRolePair
    ReactionRolePanel --> ReactionRoleMode
    ReactionRoleService --> ReactionRoleRepository
    ReactionRoleRepository ..> ReactionRolePanel
    RoleToggleService --> RoleBindingRepository
    RoleBindingRepository ..> RoleBinding
    StorageConfig ..> Repositories : fabrica
    Repositories --> GuildConfigRepository
    Repositories --> ReactionRoleRepository
    Repositories --> RoleBindingRepository
    PanelService --> GuildConfigService
    PanelService --> ReactionRoleRepository
    PanelService --> DiscordClient
    MemberEvent ..> GuildConfig : canal e embed
```

Implementações dos repositories (adaptadores): `InMemory*` (testes),
`JsonFile*` (fallback), `Mongo*` e `Sql*` em `bot/storage.py` — todas atrás
das mesmas portas, sem o domínio saber qual está ativa.

### 6.3 Sequência — login SSO no painel

```mermaid
sequenceDiagram
    actor Admin
    participant Painel
    participant Discord
    participant Sessao as Session Store

    Admin->>Painel: GET /auth/discord/login
    Painel->>Painel: gera state assinado anti-CSRF
    Painel-->>Admin: redirect para OAuth2 do Discord
    Admin->>Discord: autoriza identify + guilds
    Discord-->>Admin: redirect com code + state
    Admin->>Painel: GET /auth/discord/callback
    Painel->>Painel: valida state
    Painel->>Discord: troca code por access+refresh token (back-end)
    Painel->>Discord: GET /users/@me
    Painel->>Sessao: persiste sessao no servidor (tokens criptografados, 7 dias rolantes)
    Painel-->>Admin: cookie HttpOnly assinado + painel
    Admin->>Painel: GET /api/frontend/bootstrap
    Painel->>Painel: filtra dono/admin + Sophia presente
    Painel-->>Admin: guilds + breadcrumb + estado/preferencias restaurados
    Note over Painel,Sessao: uso valido rola validade e renova cookie; access vencido usa refresh
```

### 6.4 Sequência — cargo por reação

```mermaid
sequenceDiagram
    actor Admin
    actor Membro
    participant Painel
    participant Discord
    participant Bot
    participant Repo as ReactionRoleRepository

    Admin->>Painel: cria painel emoji para cargo + modo
    Painel->>Repo: salva painel
    Admin->>Painel: publicar
    Painel->>Discord: posta embed e adiciona reacoes (REST, token do bot)
    Painel->>Repo: grava message_id
    Membro->>Discord: reage com emoji
    Discord-->>Bot: on_raw_reaction_add
    Bot->>Repo: find_by_message(guild, canal, mensagem)
    Bot->>Bot: aplica modo e checa hierarquia/permissao
    Bot->>Discord: atribui ou remove cargo
    Membro->>Discord: remove a reacao
    Discord-->>Bot: on_raw_reaction_remove
    Bot->>Discord: ajusta cargo conforme o modo
```

### 6.5 Sequência — boas-vindas de novo membro

```mermaid
sequenceDiagram
    actor Membro
    participant Discord
    participant Bot
    participant Config as GuildConfigService

    Membro->>Discord: entra no servidor
    Discord-->>Bot: on_member_join (intent de membros)
    Bot->>Config: get_or_create(guild_id)
    alt boas-vindas ligadas e canal definido
        Bot->>Bot: monta embed com variaveis
        Bot->>Discord: posta no canal configurado
    else desligado ou sem canal
        Bot->>Bot: silencio, sem erro
    end
```

### 6.6 Implantação (VM hoje, nuvem amanhã)

```mermaid
flowchart TB
    subgraph VM[VM Ubuntu - VirtualBox hoje, nuvem depois]
        subgraph COMPOSE[Docker Compose ou systemd]
            BOTC[bot]
            PANELC[panel :8000]
            MONGOC[(mongodb)]
            PGC[(postgres)]
        end
        subgraph MONIT[Monitoramento]
            PROM[Prometheus]
            GRAF[Grafana]
            ALERT[Alertmanager]
        end
        ENV[/etc/sophia/sophia.env ou .env<br/>segredos, fora do Git/]
    end

    NAV[Navegador do admin] -->|localhost:8000 ou HTTPS| PANELC
    BOTC <-->|Gateway + REST| DISCORD[(Discord)]
    PANELC <-->|OAuth2 + REST| DISCORD
    BOTC --> MONGOC
    BOTC --> PGC
    PANELC --> MONGOC
    PANELC --> PGC
    PROM -->|/metrics + /healthz| PANELC
    GRAF --> PROM
    PROM --> ALERT
    ENV -.-> BOTC
    ENV -.-> PANELC
```

Duas formas suportadas de rodar na VM: **systemd** (serviços
`sophia-bot`/`sophia-panel` + timer de atualização) ou **Docker Compose**
(bot, painel, MongoDB e PostgreSQL com healthchecks e
`restart: unless-stopped`). Guias: [vm-guide.md](vm-guide.md),
[docker.md](docker.md), [ci-cd.md](ci-cd.md), [monitoring.md](monitoring.md).

## 7. Decisões arquiteturais (ADRs resumidas)

| # | Decisão | Motivo | Consequência |
|---|---|---|---|
| ADR-01 | Monólito modular, não microserviços | Equipe pequena, um produto, deploy simples | Escala X limitada; fronteiras internas permitem extrair depois |
| ADR-02 | Ports & Adapters + domínio puro | Testar sem Discord/banco; trocar persistência | Mais arquivos, regra de negócio isolada |
| ADR-03 | Stdlib no núcleo; `discord.py` só no Gateway | Zero dependência para CLI/painel/SSO | Painel HTTP manual; Gateway usa biblioteca madura |
| ADR-04 | JSON como contrato e fallback | Simples, inspecionável, funciona na VM hoje | Concorrência limitada; bancos assumem em produção |
| ADR-05 | MongoDB + relacional (hybrid) | Documentos flexíveis por guild + dados tabulares | Dois bancos para operar; MER/SGBD a definir |
| ADR-06 | SSO pelo Discord, sem senha própria | Identidade já existe na plataforma | Sessão persistente no servidor, rolante (7 dias) com refresh; restart não desloga |
| ADR-07 | Permissões mínimas no convite | Menor privilégio, confiança de quem convida | Recursos novos podem exigir reconvite |
| ADR-08 | CD por *pull* na VM (timer) | VM atrás de NAT, sem segredo no GitHub | Atualização em até 5 min, não instantânea |
| ADR-09 | CI no GitHub Actions + Sonar opcional | Código já está no GitHub; qualidade sem travar | Workflow aguarda ativação por admin; Sonar exige token |
| ADR-10 | Referências de UX (Loritta/Carl-bot), código próprio | Aprender com o mercado sem copiar | Funcionalidades equivalentes, implementação original |
| ADR-11 | Não adotar CQRS agora | Sophia ainda é pequena e Ports & Adapters já separa bem leitura e escrita | Modelo único de leitura/escrita; CQRS reavaliado quando a leitura crescer muito mais que a escrita |
| ADR-12 | Gateway AWS como borda única client→server (desenho, §5.5.1) | Pedido do Paulo; TLS/roteamento/rate limit num lugar só, sem regra de negócio na borda | Produto AWS a fechar (Paulo/Sr. Cléo); autorização fina continua no server |
| ADR-13 | Gerenciador único de tokens rolantes/revogáveis (desenho, §5.5.2) | Sessão, acesso comercial, OS e campanha compartilham expiração de 7 dias e revogação auditada | Unifica a sessão atual e o modelo empresa/token; inadimplência revoga acesso sem apagar dados |

### ADR-11 — CQRS: não agora, reavaliar com gatilhos claros

**Decisão (15/12/2026):** não adotar CQRS (separação dos modelos de
comando/escrita e consulta/leitura) neste momento.

**Motivo:** a Sophia ainda é pequena — um monólito modular, poucos
processos (bot e painel) e volume baixo de servidores/usuários. A
arquitetura atual em camadas (Ports & Adapters, domínio puro, services e
repositories) já separa bem as responsabilidades: quem escreve passa pelos
services e repositories, e quem lê (painel, dashboard, API) consome os
mesmos contratos sem acoplar regra de negócio à apresentação. Adicionar
CQRS agora traria complexidade sem benefício proporcional: dois modelos
para manter, projeções para sincronizar e consistência eventual para
explicar e testar.

**Consequência:** seguimos com um único modelo de dados por agregado
(configuração por guild, painéis de reaction roles, RBAC, auditoria),
persistido em MongoDB/relacional/JSON conforme o backend. Otimizações de
leitura pontuais (índices, consultas agregadas, cache) vêm antes de uma
mudança estrutural.

**Quando reavaliar:** se a leitura crescer muito mais que a escrita — por
exemplo, dashboard e registro de eventos/auditoria consultados com
frequência por muitos servidores, relatórios pesados competindo com as
escritas do bot, ou necessidade de escalar leitura de forma independente
(réplicas/projeções). Nesse cenário, o caminho natural é começar pequeno:
projeções de leitura só para dashboard/eventos (read models derivados da
auditoria), mantendo o restante no modelo atual, e só então avaliar CQRS
mais amplo.

## 8. Qualidade

- **Testes:** suíte Python sem rede (transporte falso, fakes, SQLite
  temporário), testes JS/Python do gerador de embeds e `tsc --noEmit`.
  Meta: toda regra de domínio nasce com teste; PR sem teste de regra nova
  não aprova.
- **CI:** GitHub Actions em PR e push para `develop`/`main` — testes,
  varredura de segredos e artefato zip da baseline em push na `develop`.
  O arquivo do workflow está versionado em `deploy/github-actions-ci.yml`
  e aguarda um admin movê-lo para `.github/workflows/ci.yml` (a integração
  atual não tem permissão de workflows).
- **SonarQube/SonarCloud:** job opcional com cobertura; token só pelo secret
  `SONAR_TOKEN`; sem ele o job é pulado e o CI não quebra.
- **Segurança:** segredos só por ambiente/cofre; cookie assinado; CSRF;
  CSP/cabeçalhos; limite de corpo; erros genéricos ao cliente; token do
  bot nunca vai ao navegador nem ao CDN; `/metrics` com token opcional e
  portas de monitoramento só em `127.0.0.1`.
- **Observabilidade:** logs dos processos, `/healthz`, `/metrics`
  Prometheus (requisições por método/rota normalizada/status, duração,
  uptime), dashboard Grafana provisionado, blackbox-exporter e alertas
  (painel fora, probe falhando, 5xx alto, exportador fora) .
  Saúde do bot: presença no Discord, log e `!ping` (bot não expõe HTTP).
- **Processo:** Git Flow, PR pequeno e revisado, Dohko aprova como Tech
  Leader, card no Trello para tudo, documentação no mesmo PR.

## 9. Escalabilidade — Scale Cube (X/Y/Z)

Observação registrada pelo Dohko em 15/12/2026 e incorporada a este DAS:

> Em **Y** (funcionalidade), a arquitetura está boa: camadas e módulos
> novos entram fácil. Em **X** (mais servidores e usuários), ainda é
> limitada: um processo só e bancos locais. Para
> escalar de verdade, precisa de sharding do bot e hospedagem definitiva.

| Eixo | Significado | Estado hoje | Caminho |
|---|---|---|---|
| **X** — duplicação horizontal | Mais instâncias para mais guilds/usuários | **Limitado:** bot e painel são processos únicos; JSON local; VM única (sessão/estado já persistidos no backend compartilhado) | Sharding do Gateway, bancos gerenciados, painel stateless atrás de proxy |
| **Y** — decomposição funcional | Novas funcionalidades sem reescrever | **Bom:** módulos por capacidade atrás de ports; reaction roles, eventos e bancos entraram sem tocar o núcleo | Manter fronteiras; extrair serviço só quando um módulo pedir escala própria |
| **Z** — particionamento de dados | Separar dados por chave (guild) | **Parcial:** tudo já é chaveado por `guild_id`; config/painéis isolados por servidor | Shard por guild, índices por `guild_id`, arquivamento de guilds inativas |

### Gargalos conhecidos e gatilhos de evolução

1. **Gateway sem sharding.** O Discord exige sharding a partir de ~2.500
   guilds; antes disso, um processo atende, mas é ponto único de falha.
   Gatilho: crescimento consistente de guilds ou quedas por restart.
2. **Sessões/estado do painel.** Já persistidos no backend compartilhado
   (`panel_sessions`/`panel_states`, refresh automático), então restart não
   desloga e réplicas leem a mesma sessão — desde que usem banco
   (Mongo/SQL/hybrid), não JSON local por máquina.
3. **Persistência local/JSON.** Ótima para a VM, fraca para concorrência.
   Gatilho: produção → MongoDB/PostgreSQL gerenciados, backup e MER oficial.
4. **Sem filas/cache.** Publicações e eventos são síncronos. Gatilho:
   rajadas de eventos ou agendamento 24h → fila de jobs e cache de config.
5. **Intents privilegiadas.** Message Content e Server Members exigem
   revisão do Discord em escala (10 mil usuários). Gatilho: verificação
   do bot e crescimento da base.
6. **Painel sem HTTPS próprio.** Hoje é localhost/VM; produção pede proxy
   reverso com TLS e redirect OAuth2 final.

Nenhum desses itens bloqueia o uso atual na MabGeek; eles definem a ordem
natural de investimento quando o uso crescer — sem reescrita, graças às
fronteiras de ports/adapters.

### Requisito: 1 milhão de usuários (plano de escala)

Dohko registrou em 15/12/2026 que a Sophia precisa atender clientes
simultâneos em escala de **1 milhão de usuários**. Avaliação honesta:
**hoje ela não está apta para esse volume** (processo único do bot sem
sharding, bancos locais/VM, sem
cache/filas e hospedagem local). O plano completo — arquitetura-alvo
(sharding com AutoShardedClient, painel stateless com sessões em
Redis/banco, MongoDB replica set/sharding por `guild_id`, PostgreSQL
com pool e réplicas de leitura, cache, filas de eventos, rate limits do
Discord, hospedagem definitiva em nuvem, observabilidade e testes de
carga) e etapas por faixa (~10 mil, ~100 mil e ~1 milhão de usuários)
com gatilhos medidos — está em [scalability.md](scalability.md).

## 10. Limites atuais e planejado

**Limites atuais:** processo único; agendamento de
embeds apenas local; sem slash commands; handler de menu de seleção ainda
não no bot; Alertmanager sem destino externo por padrão; MER/SGBD e
proteção formal de branches pendentes de decisão/admin; testes reais de
cada funcionalidade dependem da VM do Sr. Cléo.

**Desenhado nesta versão (§5.5, sem código):** gateway AWS entre client e
server, gerenciador de token rolante, token por OS/campanha de 7 dias com
revogação, revogação do painel por inadimplência do plano mensal e
persistência comercial (cliente, ID Discord, ordem de compra, OS,
confirmação de pagamento) — regras de negócio a conferir com o Michel.

**Planejado (cards/roadmap):** postar embed no canal selecionado pelo painel
e via comando do bot; editor visual de embeds no painel (fase 4); slash
commands; agendamento 24h no servidor; identidade visual da tela principal;
hospedagem definitiva (nuvem) com HTTPS e sharding quando a escala pedir
(seção 9).

## 11. Documentos relacionados

- [api.md](api.md) · [openapi.yaml](openapi.yaml) — interfaces e contratos
- [database.md](database.md) — persistência MongoDB/relacional/JSON
- [admin-panel.md](admin-panel.md) · [sso-discord.md](sso-discord.md) · [backend-frontend.md](backend-frontend.md) — painel, login, sessão/estado/breadcrumb
- [bot-online.md](bot-online.md) · [multi-server.md](multi-server.md) — bot e convite
- [reaction-roles.md](reaction-roles.md) · [member-events.md](member-events.md) — cargos e eventos
- [embed-generator.md](embed-generator.md) · [mvp-readonly.md](mvp-readonly.md) — embeds e MVP
- [docker.md](docker.md) · [ci-cd.md](ci-cd.md) · [monitoring.md](monitoring.md) · [vm-guide.md](vm-guide.md) — operação
- [development-standard.md](development-standard.md) · [contributing.md](contributing.md) — padrão e processo
- [scalability.md](scalability.md) — plano de escala para 1 milhão de usuários
- [especificacao-tecnica.md](especificacao-tecnica.md) — funcionalidades, status honesto e rastreabilidade
- [ambientes-urls.md](ambientes-urls.md) · [pipelines.md](pipelines.md) — ambientes/URLs e esteiras front/back + blue/green
