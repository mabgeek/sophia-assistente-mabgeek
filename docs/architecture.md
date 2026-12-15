# Documento de Arquitetura de Software (DAS) — Sophia

Documento vivo da arquitetura da **Sophia — Assistente MabGeek**: visão,
contexto, requisitos arquiteturais, decisões (ADRs), módulos, diagramas UML
(em Mermaid, renderizados pelo GitHub), implantação, qualidade e
escalabilidade. Para o padrão de código e processo, veja
[development-standard.md](development-standard.md); para as interfaces, veja
[api.md](api.md) e [openapi.yaml](openapi.yaml).

| Item | Valor |
|---|---|
| Versão do documento | 2.0 (15/12/2026) |
| Baseline descrita | `develop` pós-PR nº 20 (monitoramento) |
| Stack | Python 3.12 (back-end) · TypeScript (tipos/front) · Discord API v10 (REST + Gateway) |
| Persistência | MongoDB + relacional (PostgreSQL/SQLite), JSON como fallback local |
| Implantação | VM Ubuntu (systemd ou Docker Compose); hospedagem definitiva planejada |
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
| Segurança | Segredos só por ambiente; sessão assinada HttpOnly; CSRF nas mutações; permissões mínimas no convite; varredura de segredos no CI |
| Disponibilidade | Processo único com restart automático (systemd/Docker `unless-stopped`); fallback de intent de membros; JSON local se bancos não configurados |
| Testabilidade | Domínio puro + transporte falso; suíte sem rede/token (95 testes) |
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
| SSO Discord | `sso/` | OAuth2 `identify`+`guilds`, sessão assinada, handlers |
| Painel web | `panel/` | GUI pt-BR, API JSON, autorização por servidor, CSRF, `/healthz`, `/metrics` |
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
`identify`+`guilds`, `state` anti-CSRF assinado, cookie de sessão
`HttpOnly`/`SameSite=Lax`/`Secure` (exceto localhost), token do usuário só
na memória do processo. O painel lista apenas servidores onde o usuário é
dono/administrador/tem Gerenciar Servidor **e** a Sophia está presente;
edição exige as duas condições (senão 403). Mutações exigem `X-CSRF-Token`.

### 5.3 Gerador de embeds

Página autocontida (sem dependências externas) com builder, preview ao vivo,
validação dos limites do Discord, import/export JSON, envio por webhook,
templates com variáveis, agendamento **local** (página aberta) e Components
V2. Botões/menus interativos exigem publicação pelo bot; botões de link
funcionam por webhook. Editor visual dentro do painel e slash commands são
planejados (fase 4), assim como postar embed em canal selecionado pelo
painel/comando (cards criados, ainda não implementados).

### 5.4 Persistência

Três agregados — config por servidor, painéis de reaction role e vínculos de
button role — atrás de repositories com quatro backends intercambiáveis:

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
    Painel->>Discord: troca code por access token (back-end)
    Painel->>Discord: GET /users/@me e /users/@me/guilds
    Painel->>Sessao: cria sessao em memoria
    Painel-->>Admin: cookie HttpOnly assinado + painel
    Admin->>Painel: GET /api/guilds
    Painel->>Painel: filtra dono/admin + Sophia presente
    Painel-->>Admin: servidores configuraveis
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
| ADR-06 | SSO pelo Discord, sem senha própria | Identidade já existe na plataforma | Sessão em memória; login de novo após restart |
| ADR-07 | Permissões mínimas no convite | Menor privilégio, confiança de quem convida | Recursos novos podem exigir reconvite |
| ADR-08 | CD por *pull* na VM (timer) | VM atrás de NAT, sem segredo no GitHub | Atualização em até 5 min, não instantânea |
| ADR-09 | CI no GitHub Actions + Sonar opcional | Código já está no GitHub; qualidade sem travar | Workflow aguarda ativação por admin; Sonar exige token |
| ADR-10 | Referências de UX (Loritta/Carl-bot), código próprio | Aprender com o mercado sem copiar | Funcionalidades equivalentes, implementação original |
| ADR-11 | Não adotar CQRS agora | Sophia ainda é pequena e Ports & Adapters já separa bem leitura e escrita | Modelo único de leitura/escrita; CQRS reavaliado quando a leitura crescer muito mais que a escrita |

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
> limitada: um processo só, sessões em memória e bancos locais. Para
> escalar de verdade, precisa de sharding do bot e hospedagem definitiva.

| Eixo | Significado | Estado hoje | Caminho |
|---|---|---|---|
| **X** — duplicação horizontal | Mais instâncias para mais guilds/usuários | **Limitado:** bot e painel são processos únicos; sessão do painel em memória; JSON local; VM única | Sharding do Gateway, sessões compartilhadas (banco/Redis), bancos gerenciados, painel stateless atrás de proxy |
| **Y** — decomposição funcional | Novas funcionalidades sem reescrever | **Bom:** módulos por capacidade atrás de ports; reaction roles, eventos e bancos entraram sem tocar o núcleo | Manter fronteiras; extrair serviço só quando um módulo pedir escala própria |
| **Z** — particionamento de dados | Separar dados por chave (guild) | **Parcial:** tudo já é chaveado por `guild_id`; config/painéis isolados por servidor | Shard por guild, índices por `guild_id`, arquivamento de guilds inativas |

### Gargalos conhecidos e gatilhos de evolução

1. **Gateway sem sharding.** O Discord exige sharding a partir de ~2.500
   guilds; antes disso, um processo atende, mas é ponto único de falha.
   Gatilho: crescimento consistente de guilds ou quedas por restart.
2. **Sessões do painel em memória.** Restart pede novo login e impede
   réplicas do painel. Gatilho: hospedagem definitiva com mais de uma
   instância → sessão em banco/Redis + refresh token.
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
sharding, sessões do painel em memória, bancos locais/VM, sem
cache/filas e hospedagem local). O plano completo — arquitetura-alvo
(sharding com AutoShardedClient, painel stateless com sessões em
Redis/banco, MongoDB replica set/sharding por `guild_id`, PostgreSQL
com pool e réplicas de leitura, cache, filas de eventos, rate limits do
Discord, hospedagem definitiva em nuvem, observabilidade e testes de
carga) e etapas por faixa (~10 mil, ~100 mil e ~1 milhão de usuários)
com gatilhos medidos — está em [scalability.md](scalability.md).

## 10. Limites atuais e planejado

**Limites atuais:** processo único; sessões em memória; agendamento de
embeds apenas local; sem slash commands; handler de menu de seleção ainda
não no bot; Alertmanager sem destino externo por padrão; MER/SGBD e
proteção formal de branches pendentes de decisão/admin; testes reais de
cada funcionalidade dependem da VM do Sr. Cléo.

**Planejado (cards/roadmap):** postar embed no canal selecionado pelo painel
e via comando do bot; editor visual de embeds no painel (fase 4); slash
commands; agendamento 24h no servidor; identidade visual da tela principal;
hospedagem definitiva (nuvem) com HTTPS; sharding e sessões compartilhadas
quando a escala pedir (seção 9).

## 11. Documentos relacionados

- [api.md](api.md) · [openapi.yaml](openapi.yaml) — interfaces e contratos
- [database.md](database.md) — persistência MongoDB/relacional/JSON
- [admin-panel.md](admin-panel.md) · [sso-discord.md](sso-discord.md) — painel e login
- [bot-online.md](bot-online.md) · [multi-server.md](multi-server.md) — bot e convite
- [reaction-roles.md](reaction-roles.md) · [member-events.md](member-events.md) — cargos e eventos
- [embed-generator.md](embed-generator.md) · [mvp-readonly.md](mvp-readonly.md) — embeds e MVP
- [docker.md](docker.md) · [ci-cd.md](ci-cd.md) · [monitoring.md](monitoring.md) · [vm-guide.md](vm-guide.md) — operação
- [development-standard.md](development-standard.md) · [contributing.md](contributing.md) — padrão e processo
- [scalability.md](scalability.md) — plano de escala para 1 milhão de usuários
