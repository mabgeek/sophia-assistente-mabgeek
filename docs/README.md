# Documentação da Sophia

Índice da documentação do projeto **Sophia — Assistente MabGeek**. A ideia é
simples: ninguém precisa perguntar “onde está isso?” — está aqui, versionado
junto ao código.

## Trilhas por perfil

### 🆕 Novo desenvolvedor (chegando agora)

1. [Primeiros passos](getting-started.md) — clone, setup Python/TypeScript,
   variável de ambiente, primeiros comandos da CLI e testes.
2. [DAS — Documento de Arquitetura de Software](architecture.md) — visão,
   módulos, diagramas UML, decisões (ADRs) e escalabilidade X/Y/Z.
3. [Como contribuir](contributing.md) — do card do Trello ao merge, sem tropeçar.
4. [Git Flow](../GIT-FLOW.md) — modelo de branches aprovado (resumo oficial).
5. [Padrão de desenvolvimento](development-standard.md) — o documento completo
   aprovado: Git Flow, design patterns, qualidade e processo.
6. [API](api.md) — referência completa das interfaces (HTTP, CLI, bot, JSON),
   com [OpenAPI](openapi.yaml) das rotas do painel/SSO.

### 👀 Revisor / aprovador

1. [Como contribuir](contributing.md) — checklist de PR, quem aprova, squash × merge.
2. [Padrão de desenvolvimento](development-standard.md) — critérios de revisão
   (camadas, SOLID, testes, segredos).
3. [DAS](architecture.md) — decisões, limites e escalabilidade, para julgar o PR
   no contexto certo.
4. [CHANGELOG](../CHANGELOG.md) — o que entrou em cada versão.

### 🛠️ Quem opera o bot

1. [Operação](operations.md) — token e rotação, bot online, segurança,
   troubleshooting básico.
2. [Gerador de embeds](embed-generator.md) — publicar embeds, botões e cargos.
3. [Sophia em qualquer servidor](multi-server.md) — bot público, link de
   convite e configuração por servidor.
4. [Painel de administração](admin-panel.md) — site com login Discord para
   configurar a Sophia por servidor.
5. [Cargos por reação](reaction-roles.md) — painéis estilo Carl-bot:
   emoji → cargo, modos, publicação pelo painel.
6. [Entrada/saída de membros](member-events.md) — embeds de boas-vindas
   e despedida, canal de cada embed, Server Members Intent.
7. [Banco de dados](database.md) — MongoDB + relacional (hybrid), JSON
   como fallback, variáveis de ambiente e como subir cada banco.
   Modelo de dados (MER/RBAC): [data-model.md](data-model.md).
8. [Guia completo da VM](vm-guide.md) — do VirtualBox vazio até a Sophia
   online e o painel aberto, passo a passo para iniciante.
9. [CI/CD](ci-cd.md) — testes automáticos no GitHub e atualização
   automática da VM (timer + systemd), sem baixar zip.
   [2 aplicações em DEV](2-aplicacoes-dev.md) — front-end Node+TS e back-end Python separados. [Pipelines e ambientes](pipelines.md) — esteiras de desenvolvimento,
   teste, homologação e produção blue/green, gates e GMUD.
10. [Docker](docker.md) — bot + painel + MongoDB + PostgreSQL com um
    comando (`docker compose up -d`), sem terminais abertos.
11. [Monitoramento](monitoring.md) — Prometheus + Grafana + alertas:
    painel, healthchecks e bancos, dashboard provisionado.
12. [Segurança](security.md) — boas práticas: segredos, rotação, 2FA,
   proteção de branches, HTTPS, RBAC, backup e checklist de produção.
13. [Escalabilidade](scalability.md) — plano para 1 milhão de usuários:
   avaliação atual, sharding, painel stateless, bancos, cache/filas e
   etapas com gatilhos.
14. [Primeiros passos](getting-started.md) — rodar a CLI para consultar
   servidores, canais e mensagens.
15. [API](api.md) — rotas HTTP, CLI, formatos JSON, ambiente, limites e
   teste de saúde/online do bot.

## Mapa completo

| Documento | Para quê |
|---|---|
| [../README.md](../README.md) | Visão geral, estrutura e início rápido |
| [getting-started.md](getting-started.md) | Setup do ambiente e primeiros comandos |
| [architecture.md](architecture.md) | DAS: visão, contexto, módulos, UML (Mermaid), ADRs, implantação, qualidade e escalabilidade X/Y/Z |
| [especificacao-tecnica.md](especificacao-tecnica.md) | Especificação técnica de todas as funcionalidades: jornadas/módulos, regras, RBAC, dados, aceite, status honesto (mergeado/PR aberto/local/planejado), rastreabilidade e perguntas abertas |
| [contributing.md](contributing.md) | Fluxo de contribuição e checklist de PR |
| [development-standard.md](development-standard.md) | Padrão oficial aprovado (Git Flow + design patterns) |
| [../GIT-FLOW.md](../GIT-FLOW.md) | Modelo de branches em uma página |
| [embed-generator.md](embed-generator.md) | Gerador de embeds, webhook × bot, button roles |
| [operations.md](operations.md) | Operação, segurança e troubleshooting |
| [security.md](security.md) | Segurança: segredos só por ambiente, rotação, 2FA do time, proteção de branches, HTTPS/reverse proxy, permissões mínimas, RBAC/senhas com hash, auditoria, backup/restauração, dependências, SonarQube/CI e checklist de produção |
| [sso-discord.md](sso-discord.md) | SSO com Discord (OAuth2): portal, variáveis, fluxo e segurança |
| [bot-online.md](bot-online.md) | Bot online (Gateway): presença, comandos, button roles, systemd |
| [multi-server.md](multi-server.md) | Sophia em qualquer servidor: bot público, link de convite, config por servidor |
| [admin-panel.md](admin-panel.md) | Painel web de administração: SSO Discord, servidores do usuário, config e botões de cargo |
| [reaction-roles.md](reaction-roles.md) | Cargos por reação estilo Carl-bot: painéis emoji → cargo, modos (normal/unique/binding/verify/drop/reversed), publicação e hierarquia |
| [member-events.md](member-events.md) | Entrada/saída de membros: embeds de boas-vindas/despedida, canal de cada embed, variáveis, Server Members Intent e fallback |
| [database.md](database.md) | Persistência: MongoDB + relacional (hybrid), JSON como fallback, qual dado vai para qual banco, como subir/configurar |
| [data-model.md](data-model.md) | Modelo de dados (proposta p/ Cléo Gomes e Michel Piroutek): MER com UML/Mermaid, MongoDB (coleções, índices, validadores), RBAC usuário → perfis → permissões → funcionalidades, time de desenvolvimento e migração do JSON |
| [vm-guide.md](vm-guide.md) | Guia completo de instalação na VM (VirtualBox + Ubuntu): rede, SSH, portal, bot + painel, troubleshooting |
| [admin-area.md](admin-area.md) | Área privada do time: login usuário/senha próprio + RBAC, dashboard de status e auditoria |
| [scalability.md](scalability.md) | Plano de escala para 1 milhão de usuários: avaliação honesta do estado atual, arquitetura-alvo (sharding do bot, painel stateless/sessões compartilhadas, MongoDB replica set/sharding, PostgreSQL pool/réplicas, cache, filas, rate limits, nuvem, observabilidade/testes de carga) e etapas 10k/100k/1M com gatilhos |
| [monitoring.md](monitoring.md) | Monitoramento: `/metrics` Prometheus no painel, Grafana com dashboard provisionado, healthchecks e alertas |
| [docker.md](docker.md) | Docker: Dockerfile + Compose (bot, painel, MongoDB, PostgreSQL), subir/atualizar com um comando, logs e troubleshooting |
| [ci-cd.md](ci-cd.md) | CI/CD: GitHub Actions (testes, varredura de segredos, artefato baseline) e atualização automática da VM via timer/systemd |
| [pipelines.md](pipelines.md) | Pipelines/esteiras: desenvolvimento, teste, homologação e produção blue/green (gatilhos, gates, OIDC/SSM, rollback, ativação AWS e GMUD) |
| [ambientes-urls.md](ambientes-urls.md) | Ambientes e URLs: fonte única das URLs dev/tst/hml/produção blue/green, front/back separados, responsáveis e estado honesto (a publicar/no ar) |
| [api.md](api.md) | Referência completa da API: rotas HTTP do painel/SSO, CLI, bot, formatos JSON, variáveis de ambiente, limites e teste de saúde/online |
| [openapi.yaml](openapi.yaml) | Especificação OpenAPI 3.0.3 das rotas HTTP do painel/SSO |
| [wiki/Home.md](wiki/Home.md) | Wiki do projeto versionada no repositório (Home, arquitetura, instalação, painel, banco/MER, CI/CD/Docker, monitoramento, contribuição) + guia para publicar na aba Wiki do GitHub |
| [patch-notes.md](patch-notes.md) | Patch notes: o que mudou, em linguagem de equipe/cliente, atualizado a cada merge |
| [patch-notes-dev.md](patch-notes-dev.md) | Patch notes DEV: baseline develop até o PR nº 49 (front/back/bot/infra), limitações e critérios de aceite |
| [../CHANGELOG.md](../CHANGELOG.md) | Histórico de versões (registro técnico) |

## Como manter esta documentação

- Documentação muda **no mesmo PR** do código que ela descreve.
- **Patch notes a cada merge:** toda atualização preenche [patch-notes.md](patch-notes.md) (e o `CHANGELOG.md`) na mesma entrega; sem entrada, o revisor não aprova o merge.
- Texto em pt-BR, identificadores e nomes de arquivo em inglês.
- Não inventar funcionalidade: o que é planejado entra marcado como
  **planejado**, com a fase correspondente.
- Segredo nenhum em documento: token e URL de webhook só no cofre seguro.

- [MVP somente leitura](mvp-readonly.md) — Discord → arquivo organizado/Dropbox.


## Banco de dados: acesso por perfil

- [Acesso ao banco por perfil](database-access-by-role.md) — matriz QA, arquitetos, Tech Leader (TL), sustentação e DBA por ambiente; infraestrutura provê o acesso aprovado; **sem credenciais** no Git/Wiki. Resumo na Wiki versionada: [wiki/Acesso-ao-banco-por-perfil.md](wiki/Acesso-ao-banco-por-perfil.md).
