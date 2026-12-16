# Plano de escala da Sophia — rumo a 1 milhão de usuários

Documento de planejamento (pt-BR) pedido por Dohko (Tech Leader) em
15/12/2026: a Sophia precisa, no futuro, atender clientes simultâneos em
escala de **1 milhão de usuários**. Este documento registra a avaliação
honesta do estado atual, a arquitetura-alvo e as etapas de evolução com
gatilhos objetivos — para investir na hora certa, sem reescrita e sem
superengenharia antecipada.

> **Resumo executivo:** hoje a Sophia **não está apta** para 1 milhão de
> usuários. Ela foi construída corretamente para o estágio atual (bot
> público em crescimento, hospedado na VM do Sr. Cléo), com fronteiras
> (Ports & Adapters) que permitem evoluir. Chegar a 1 milhão é um caminho
> conhecido — sharding do bot, painel stateless, bancos gerenciados,
> cache, filas e hospedagem em nuvem — executado em etapas conforme os
> gatilhos abaixo forem atingidos.

## 1. O que significa "1 milhão de usuários"

Antes de dimensionar, três números diferentes importam — e eles não são
a mesma coisa:

| Métrica | O que é | Por que importa |
|---|---|---|
| **Usuários alcançados** | Soma dos membros dos servidores (guilds) onde a Sophia está | Define verificação/intents no Discord e volume potencial |
| **Guilds** | Servidores com a Sophia instalada | Define o número de shards do Gateway |
| **Usuários simultâneos ativos** | Quem interage (comando, reação, painel) ao mesmo tempo | Define CPU, banco, cache e filas |

Um bot em servidores grandes alcança 1 milhão de membros com poucas
centenas de guilds — mas com rajadas enormes de eventos (entrada de
membros, reações). Já 1 milhão de usuários em servidores pequenos
significa dezenas de milhares de guilds — e aí o gargalo é o Gateway.
O plano abaixo cobre os dois cenários; os gatilhos são medidos, não
chutados.

## 2. Avaliação honesta do estado atual

| Componente | Estado hoje | Suporta 1M? |
|---|---|---|
| Bot (Gateway) | Um processo `discord.py` sem sharding, na VM | **Não** — ponto único de falha; o Discord exige sharding a partir de ~2.500 guilds |
| Painel web | Um processo; sessão/estado persistidos no backend compartilhado | **Parcial** — restart não desloga e réplicas são possíveis com Mongo/SQL/hybrid (não com JSON local por máquina); falta proxy/HTTPS/HA |
| Persistência | JSON local ou MongoDB/PostgreSQL na mesma VM (Docker) | **Não** — sem replica set, sem pool dimensionado, sem backup fora da VM |
| Cache/filas | Não há; tudo síncrono | **Não** — rajada de eventos trava o processo |
| Hospedagem | VM local (VirtualBox, NAT), terminais/systemd | **Não** — sem HTTPS público, sem alta disponibilidade, rede doméstica |
| Observabilidade | `/metrics` Prometheus + Grafana + alertas básicos | **Parcial** — boa base; falta métrica de shards/eventos e destino externo de alertas |
| Arquitetura | Monólito modular, Ports & Adapters, dados chaveados por `guild_id` | **Sim, como base** — é o que permite evoluir sem reescrever (eixo Y/Z do DAS) |

Conclusão: o desenho está certo para crescer; a **operação** é que está
no estágio inicial. Nenhum item acima exige trocar de linguagem ou
reescrever o domínio — são trocas de adaptadores e de infraestrutura,
exatamente o que Ports & Adapters foi escolhido para permitir.

## 3. Arquitetura-alvo (1M de usuários)

```mermaid
flowchart LR
    D[Discord Gateway] --> S1[Shard 1]
    D --> S2[Shard 2]
    D --> SN[Shard N]
    S1 & S2 & SN --> Q[Fila de eventos/jobs]
    Q --> W[Workers]
    U[Usuários] --> LB[Proxy HTTPS / load balancer]
    LB --> P1[Painel réplica 1]
    LB --> P2[Painel réplica 2]
    P1 & P2 --> R[(Redis: sessões + cache)]
    W & P1 & P2 --> M[(MongoDB replica set / sharded)]
    W & P1 & P2 --> PG[(PostgreSQL + pool + réplicas de leitura)]
    S1 & S2 & SN & W & P1 & P2 --> O[Prometheus/Grafana/alertas]
```

### 3.1 Bot: sharding do Gateway

- Usar `discord.py` com **AutoShardedClient** (ou shards gerenciados
  manualmente quando o controle fino for necessário): cada shard cuida
  de um subconjunto das guilds; o Discord recomenda/exige sharding a
  partir de ~2.500 guilds por conexão.
- Processo do bot **stateless**: nenhuma configuração só em memória —
  config por guild vem do banco/cache, para qualquer shard atender
  qualquer evento da sua fatia e restart não perder estado.
- Respeitar os **rate limits do Discord** (limite global por token e
  limites por rota): fila de saída com backoff, nunca rajada direta;
  tratar `429` como sinal para desacelerar, não para repetir mais forte.
- **Verificação do bot** e revisão de intents privilegiadas (Message
  Content, Server Members) são obrigatórias ao crescer (verificação a
  partir de 100 guilds; revisão de intents em escala de dezenas de
  milhares de usuários) — planejar o processo com antecedência, pois
  depende do Discord.
- Em escala muito grande, avaliar **large bot sharding**/clusters de
  shards em máquinas separadas, coordenados por um serviço de
  orquestração de shards.

### 3.2 Painel: stateless com sessões compartilhadas

- Sessões fora da memória do processo: **Redis** (ou tabela no banco)
  com TTL; access token do Discord continua só no servidor.
- N réplicas do painel atrás de **proxy reverso HTTPS** com balanceador;
  qualquer réplica atende qualquer usuário (sem sticky session).
- Cache de leitura (config por guild, lista de servidores do usuário)
  com invalidação ao salvar — o painel é leitura-pesada, escrita-leve.
- Rate limiting por IP/usuário nas rotas de login e API.

### 3.3 Bancos de dados

- **MongoDB**: replica set (alta disponibilidade) primeiro; sharding por
  `guild_id` quando o volume/concorrência pedir — a chave já é o eixo Z
  natural do modelo (ver [data-model.md](data-model.md)).
- **PostgreSQL**: pool de conexões (ex.: PgBouncer), réplicas de leitura
  para dashboard/auditoria, índices por `guild_id`/data; particionar a
  tabela de auditoria por mês quando ela crescer.
- **Redis**: sessões, cache de configuração e, se necessário, locks
  distribuídos curtos (ex.: publicar painel uma única vez).
- Backup automático **fora da máquina** + restauração testada
  (ver [security.md](security.md)).

### 3.4 Filas e trabalho assíncrono

- Eventos que não precisam de resposta imediata (boas-vindas em rajada,
  agendamento de embeds 24h, sincronização/arquivamento, relatórios)
  vão para uma **fila** (ex.: Redis Streams/RQ, RabbitMQ ou SQS,
  conforme a hospedagem) com workers escaláveis à parte.
- Idempotência: cada job carrega chave única (guild + evento), para
  reprocessar sem duplicar cargo/mensagem.
- Agendamento 24h deixa de ser local no navegador e vira job no servidor.

### 3.5 Hospedagem definitiva

- Sair da VM local para **nuvem** (a MabGeek já cogitou AWS): bot,
  painel, workers, Redis e bancos como serviços gerenciados ou
  containers orquestrados, com deploy pelo CI/CD existente.
- HTTPS com domínio próprio e redirect OAuth2 final; segredos em cofre
  do provedor; ambientes separados (produção × homologação).
- Alta disponibilidade mínima: nenhuma peça única cuja queda derrube a
  Sophia inteira; restart automático e healthchecks já existentes
  (`/healthz`, `/metrics`) viram critério do orquestrador.

### 3.6 Observabilidade e testes de carga

- Métricas por **shard** (guilds, eventos/s, latência do Gateway),
  profundidade da fila, tempo de resposta do painel, erros `429` do
  Discord e saturação de banco — além do que já existe em
  [monitoring.md](monitoring.md).
- Alertas com destino externo (e-mail/Slack) e plantão definido.
- **Testes de carga** antes de cada salto de etapa: simular rajada de
  eventos e acessos ao painel; registrar o teto medido de cada
  configuração para o próximo gatilho ser fato, não opinião.
- CQRS continua **não adotado** (ADR-11 do DAS): se a leitura do
  dashboard/auditoria virar gargalo medido, projeções de leitura
  pontuais entram antes de qualquer mudança estrutural.

## 4. Etapas por faixa de usuários (com gatilhos)

| Etapa | Faixa | Foco | Gatilho para entrar |
|---|---|---|---|
| **0 — Hoje** | Até ~10 mil usuários / dezenas de guilds | VM + Docker, monitoramento, backup, CI/CD | Estado atual |
| **1 — Produção sólida** | ~10 mil usuários | Hospedagem definitiva com HTTPS, bancos gerenciados (replica set), sessões em Redis, verificação do bot/intents, backup testado | Bot público crescendo, painel acessado fora da rede local, ou primeira queda que afete usuários |
| **2 — Escala horizontal** | ~100 mil usuários / milhares de guilds | Sharding do bot (AutoShardedClient), réplicas do painel, cache de config, fila para eventos/agendamentos, pool de conexões | Aproximar de 2.500 guilds, CPU/memória do processo único saturando, ou rajadas causando atraso |
| **3 — Grande escala** | ~1 milhão de usuários | Clusters de shards, MongoDB sharded por `guild_id`, réplicas de leitura, workers por tipo de job, testes de carga contínuos, plantão/alertas externos | Dezenas de milhares de guilds ou milhões de membros alcançados; limites medidos da etapa 2 |

Regras das etapas:

- **Não pular etapa por vaidade**: cada salto custa dinheiro e
  complexidade; o gatilho medido autoriza o investimento.
- **Não esperar quebrar**: gatilho é sinal antecipado (ex.: 70% do teto
  medido), não o incidente.
- Cada etapa entra por PR pequeno, com card no Trello, documentação no
  mesmo PR e aprovação do Tech Leader — o processo não muda com a escala.

## 5. Riscos e limites externos

- **Limites do Discord** (rate limits, intents, verificação) são teto
  externo: arquitetura nenhuma contorna; o desenho respeita e desacelera.
- **Custo**: nuvem, bancos gerenciados e Redis têm custo mensal crescente;
  dimensionar por etapa e revisar a cada salto.
- **Dados pessoais**: em escala, retenção de auditoria e privacidade
  (LGPD) precisam de política explícita (ver [security.md](security.md)).
- **Equipe**: plantão, resposta a incidente e suporte ao usuário final
  viram processo, não favor — registrar responsáveis por etapa.

## 6. Documentos relacionados

- [architecture.md](architecture.md) — DAS: Scale Cube X/Y/Z e ADR-11 (CQRS)
- [data-model.md](data-model.md) — MER, MongoDB e chave `guild_id`
- [database.md](database.md) — persistência atual (hybrid/JSON)
- [monitoring.md](monitoring.md) — Prometheus/Grafana/alertas
- [docker.md](docker.md) · [ci-cd.md](ci-cd.md) — operação e deploy atuais
- [security.md](security.md) — segredos, backup e checklist de produção
- [multi-server.md](multi-server.md) — bot público, convite e verificação
