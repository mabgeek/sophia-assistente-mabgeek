# Especificação técnica — Sophia (todas as funcionalidades)

> **Versão:** 1.0 · **Data:** 2026-12-16 · **Status:** v1 para revisão do
> Michel Piroutek (negócio) e do Sr. Cléo (arquiteto da aplicação)
>
> **Autor:** Dohko (Tech Leader) · **Arquiteto da aplicação:** Sr. Cléo ·
> **Arquiteto de negócios/revisor:** Michel Piroutek · **Gerente de
> projetos:** Nones Bezerra · **Infraestrutura/AWS:** Paulo Ferreira ·
> **Front-end TypeScript:** Rebeca Gomes
>
> Este documento especifica **todas** as funcionalidades conhecidas da
> Sophia — as que já estão na `develop`, as em PR aberto, as preparadas
> localmente e as planejadas — sempre com o **status honesto** de cada
> uma. Ele é o mapa; o detalhe de contrato continua nos documentos
> ligados em cada seção ([api.md](api.md), [openapi.yaml](openapi.yaml),
> [architecture.md](architecture.md) etc.). Se este documento e o código
> divergirem, o código e os testes vencem — e a divergência vira correção
> neste documento no mesmo PR que a perceber.

## Como ler

### Status usados

| Status | Significado |
|---|---|
| **Mergeado** | Está na branch `develop`, com testes e CI verde. Pode ainda faltar teste real na VM/Discord — quando faltar, está dito. |
| **PR aberto** | Implementado em pull request ainda não mergeado. Não é entrega até mergear. |
| **Preparado local** | Código pronto e testado em cópia local, **sem push** para o GitHub. Não está no repositório. |
| **Planejado** | Especificado/backlog (card, jornada ou proposta). Não há código. |
| **Fora de escopo** | Decisão registrada de **não fazer** (Termos do Discord, lei ou produto). |

### Atores

| Ator | Quem é | Acesso típico |
|---|---|---|
| Visitante | Pessoa sem login na janela principal | Vê apresentação, convida a Sophia, entra com Discord |
| Usuário Discord | Pessoa autenticada via SSO (`identify`+`guilds`) | Vê os servidores que administra; configura onde a Sophia está |
| Admin do servidor | Dono, Administrador ou “Gerenciar servidor” no Discord | Configura a Sophia naquele `guild_id` (RBAC por servidor) |
| Membro do servidor | Participante comum da comunidade | Usa comandos, reações e botões; recebe boas-vindas |
| Time MabGeek | Conta própria de administração (usuário/senha) ou ID em `SOPHIA_ADMIN_USER_IDS` | Dashboard, auditoria e CRUD de RBAC conforme perfil |
| Operador/DevOps | Quem roda bot/painel (VM hoje; AWS planejada) | CLI, `.env`, Docker/systemd, pipelines |
| Sophia (bot) | Aplicação Discord com token próprio | Gateway + REST, permissões mínimas, nunca Administrator |

### Regras transversais (valem para tudo)

1. **Isolamento por `guild_id`:** configuração, painéis, auditoria e dados
   de comunidade pertencem a um servidor. Nenhuma rota de servidor aceita
   usuário sem permissão naquele servidor (403), e nenhum dado de um
   servidor vaza para outro.
2. **Login nunca pede o bot:** o SSO usa só `identify guilds`. Convidar a
   Sophia é outro fluxo OAuth2 (`bot`+`applications.commands`), separado.
3. **Servidor é a fonte da verdade:** estado e configurações persistem no
   back-end. Dado não salvo é perdido ao perder a sessão; não há rascunho
   local recuperável nem token/estado em `localStorage`.
4. **Sem dado fictício como real:** módulo sem back-end devolve
   `data: null` + motivo; tela em demonstração é sinalizada como demo.
5. **Segredo só por ambiente/cofre:** token do bot, Client Secret, URIs
   com senha e URL de webhook nunca entram em código, documento, card,
   chat ou log. Neste documento, variáveis aparecem **só pelo nome**.
6. **Entrega completa:** funcionalidade só fecha com código + testes +
   documentação + card no Trello + patch notes/CHANGELOG no mesmo PR.
7. **Referência não é cópia:** Loritta, Carl-bot, Dyno e Nix são
   referência de UX/comportamento. Código e assets são próprios.

## 1. Visão e arquitetura

**Objetivo:** tirar trabalho manual da administração de comunidades do
Discord (configuração, cargos, boas-vindas, registros e, no roadmap,
moderação, suporte e engajamento), com a MabGeek como piloto e venda por
assinatura como destino comercial (ver §13).

**Stack:** Python no back-end (núcleo só com biblioteca padrão;
`discord.py` apenas no adaptador do Gateway), TypeScript no front-end
novo (PR nº 31, aberto), HTML/CSS/JS sem build no painel atual e no
gerador de embeds. Arquitetura em camadas com Ports & Adapters: domínio
puro e testável sem Discord/banco, services com os casos de uso,
repositories como portas e adaptadores para Discord, HTTP e persistência.
Monólito modular (ADR-01), sem CQRS por enquanto (ADR-11). Detalhe no
[DAS](architecture.md).

```mermaid
flowchart LR
    U[Usuário/Admin] -->|HTTPS planejado| P[Painel web + API]
    U -->|SSO identify+guilds| D[Discord OAuth2]
    M[Membro] -->|comandos, reações, botões| G[Bot Gateway]
    P --> S[Services / domínio]
    G --> S
    S --> R[(MongoDB / relacional / JSON)]
    P --> A[Auditoria]
    S -->|REST com token do bot| D
    CLI[CLI do operador] --> S
```

**Processos:** bot e painel são processos separados que compartilham o
mesmo backend de persistência; salvar no painel vale para o bot online
sem reiniciar. Hoje rodam na VM local do Sr. Cléo (Docker Compose ou
systemd); a nuvem AWS está preparada, não no ar (§15).

**Critérios de aceite transversais:** regra nova nasce com teste sem rede;
PR para `develop` com CI verde e revisão do TL; nenhum segredo no diff;
documentação e patch notes no mesmo PR.

## 2. Jornada de entrada: janela principal, convite e escolha de servidor

### 2.1 Janela principal e Painel de controle — PR aberto (nº 31)

- **Objetivo:** primeira tela pública da Sophia e entrada para o painel.
- **Fluxo definido pelo Sr. Cléo:** três botões centrais (convidar a
  Sophia, “Saiba mais” e visão do cliente); “Entrar com Discord” é só
  autenticação; o botão **“Painel de controle”** leva, após o login, à
  janela de escolha do servidor e só depois à janela do cliente daquele
  servidor. Usuário/SSO no topo, tema claro/escuro e i18n PT-BR/EN/ES.
- **Estado:** front TypeScript da Rebeca no PR nº 31 (visual aprovado pelo
  Sr. Cléo; ajustes de revisão aplicados em 2026-12-16), **em conflito com
  a `develop`** em CHANGELOG/patch notes e aguardando checks/merge. O
  back-end que ele consome já está mergeado (§3 e §5). Na `develop` atual,
  a tela servida é a do painel em `panel/static/`, sem a janela nova, e
  `frontend/` é só biblioteca de tipos/formatadores TypeScript, sem UI.
- **Fonte do front:** a Rebeca anunciou em 2026-12-16 a **especificação
  UX completa** em `docs/especificacao-ux-sophia.md` dentro do PR nº 31
  (14 jornadas, sessão/RBAC, acessibilidade e Premium), com testes
  26/26. Ela é a referência de UX/telas; esta especificação técnica não
  duplica o conteúdo dela e a trata como **em PR aberto, não mergeada**
  — os preços Premium citados nela seguem como divergência pendente de
  decisão do Sr. Cléo (§13).
- **Acessibilidade/responsivo:** requisito do front novo (navegação por
  teclado, contraste nos dois temas, layout móvel); evidência são os
  testes do PR nº 31, a revalidar após o merge.
- **Aceite:** visitante convida sem logar; login não convida o bot;
  usuário logado escolhe servidor antes de ver módulos; tema/idioma
  persistem pelo estado do servidor (§3.3).

### 2.2 Convite do bot e multi-servidor — Mergeado

- **Objetivo:** qualquer servidor pode adicionar a Sophia (bot público),
  com permissões mínimas e configuração isolada por `guild_id`.
- **Fluxo:** `invite-url` na CLI (ou `invite_url` do bootstrap) gera o
  OAuth2 `bot`+`applications.commands` sem Administrator; o admin do
  servidor autoriza; a Sophia passa a responder naquele servidor com a
  configuração padrão até ser ajustada no painel.
- **Permissões pedidas** (cada uma com motivo em
  [multi-server.md](multi-server.md)): ver canais, enviar mensagens,
  incorporar links, adicionar reações, gerenciar mensagens (modos de
  reação que removem a reação), gerenciar cargos (cargos por
  reação/botão) e usar comandos de aplicação. Recurso novo pode exigir
  reconvite — nunca pedir Administrator “para garantir”.
- **Erros:** sem permissão no canal, a ação falha com registro em log e
  sem derrubar o processo; cargo da Sophia abaixo do cargo alvo faz o
  Discord recusar a atribuição (hierarquia é pré-requisito operacional).
- **Aceite:** convite não concede Administrator; dois servidores têm
  configurações independentes (testes de multi-guild); login continua
  sem escopo `bot`.
- **Pendente operacional:** desligar “Requer concessão de código OAuth2”
  no portal para o convite público fluir (dono da aplicação).

### 2.3 Escolha de servidor e favoritos — Mergeado (back-end)

- `GET /api/guilds` lista os servidores administráveis marcando
  `sophia_present`; servidor sem a Sophia oferece o convite.
- Favoritos (`favorite_guild_ids`, PR nº 35): até 100 IDs, deduplicados
  na ordem, só de servidores administrados; limpar com `[]`; persistidos
  por usuário no servidor e restaurados após logout/expiração.
- **Erros:** formato inválido → 400; servidor fora do acesso → 403;
  escrita sem CSRF → 403.

## 3. Identidade, sessão e estado do usuário

### 3.1 SSO Discord — Mergeado

- **Fluxo:** `GET /auth/discord/login` redireciona com `state`
  anti-CSRF e escopos `identify guilds` (a configuração recusa qualquer
  outro); o callback troca o código no back-end (Client Secret só no
  servidor), cria a sessão e volta para `/`. O front nunca cria sessão
  a partir de `?code=` nem guarda token.
- **Saídas:** `GET /auth/me` e `GET /api/me` (usuário, CSRF, sessão,
  convite); `POST /auth/logout` com CSRF.
- **Aceite:** escopo `bot` no login é recusado em teste; `state`
  divergente aborta; segredo nunca aparece em resposta/log/auditoria.
- Detalhe: [sso-discord.md](sso-discord.md), [api.md](api.md) §2.

### 3.2 Sessão persistente rolante de 7 dias — Mergeado (PR nº 33)

- Sessão guardada no servidor (`panel_sessions` no backend de
  persistência): reiniciar o painel **não** desloga. Cada uso válido rola
  a validade por mais 7 dias e renova o cookie HttpOnly assinado.
- Access/refresh tokens do Discord ficam criptografados no servidor;
  `session_id` e CSRF são guardados em hash; refresh automático renova o
  acesso; refresh revogado encerra a sessão (401), falha transitória
  preserva e responde 502.
- Sem uso por 7 dias, logout ou revogação encerram **só a sessão**:
  configurações, estado e preferências salvos permanecem.
- **Dado não salvo é perdido** ao perder a sessão, sem rascunho local
  (regra do Dohko, exposta no bootstrap em `persistence`).

### 3.3 Breadcrumb, estado e preferências — Mergeado (PRs nº 32/33/35)

- Breadcrumb gerado pelo back-end:
  `Início > Painel de controle > servidor > módulo`; o front só renderiza
  e o cliente não pode enviar breadcrumb próprio.
- `GET|PUT /api/frontend/state`: servidor selecionado, favoritos, módulo
  atual, tema (`system|light|dark`) e idioma (`pt-BR|en-US|es-ES`),
  validados no servidor com RBAC por `guild_id`.
- `GET /api/frontend/bootstrap`: contrato único do front (usuário, CSRF,
  auth, sessão, guilds, convite, catálogo de módulos, breadcrumb, estado,
  preferências, sessões e URLs), sempre `demo: false` fora de protótipo.
- Contrato completo: [backend-frontend.md](backend-frontend.md).

### 3.4 Gerenciar sessões/dispositivos — Mergeado (PR nº 36)

- `GET /api/frontend/sessions` lista sessões ativas com referência opaca
  (não é o `session_id`), `current`, rótulo do dispositivo, user-agent,
  criação, último uso e expiração rolante. IP só em hash.
- `DELETE /api/frontend/sessions/<id>` revoga uma sessão própria (CSRF);
  referência de outra pessoa → 404 sem vazar existência; revogar a atual
  limpa o cookie. `POST .../revoke-all` encerra todas, com
  `keep_current` (padrão: manter a atual).
- Time com `users.manage`: `GET|DELETE|POST /api/admin/sessions` com
  `?user_id=` para revogar sessões de um usuário (conta comprometida).
- Toda revogação é auditada; estado salvo sobrevive; dado não salvo,
  não. A tela de dispositivos no front é trabalho do PR nº 31/sequência.

### 3.5 Modelo de acesso empresa/token (Jornada 1) — Preparado local

- **Decisão do Sr. Cléo:** usuário, perfil, permissão, **empresa**,
  categoria, menu, funcionalidade e subfuncionalidade relacionados à
  entidade **token**, com validade rolante de 7 dias; expirado, perde o
  acesso sem apagar configurações. Keycloak é só referência de modelo,
  não dependência adotada. SSO continua sendo o Discord.
- **Jornada 1:** janela principal → SSO → empresa/usuário criados → token
  rolante → Painel de controle filtrado por categoria/perfil/permissão →
  expiração sem perda de configuração. Cards em EM REFINAMENTO no Trello
  (mãe `TNA5UJkE`, etapas J1.0–J1.5; modelo no card `hm7JHtnK`), prefácio
  enviado ao Michel para revisão das histórias.
- **Estado:** implementação reconciliada em cópia local (136 testes),
  **sem push**; emissão do token é pela administração e **não há cadastro
  público/self-service**. Não confundir com a sessão SSO do §3.2, que já
  está mergeada: o token/empresa é a camada comercial de acesso.
- **Aceite futuro:** menu só mostra o que o perfil permite; token
  expirado bloqueia sem apagar nada; renovação rola 7 dias; auditoria de
  emissão/revogação; histórias validadas pelo Michel antes do merge.
- **Desenho no DAS §5.5 (pedido do Paulo, 2026-12-16):** gateway AWS entre
  client e server, gerenciador único de token rolante com expiração, token
  por OS e por campanha de 7 dias com revogação, revogação do painel por
  inadimplência do plano mensal e persistência comercial confiável
  (cliente, ID Discord, ordem de compra, OS, confirmação de pagamento).
  Status: **desenho/plano, sem implementação** — só a sessão rolante de
  7 dias (§3.2, PR nº 33/36) está mergeada e o modelo empresa/token segue
  preparado local; regras de negócio a conferir com o Michel.

## 4. Painel do servidor (módulos por `guild_id`)

Contrato: `GET /api/guilds/<guild_id>/modules/<modulo>` devolve envelope
`{guild_id, module, demo: false, breadcrumb, state, data, reason?}`.
Sem sessão → 401; sem permissão de admin naquele servidor ou Sophia
ausente → 403; módulo desconhecido → 404. Escritas exigem CSRF e geram
auditoria. Catálogo no bootstrap com `status` por módulo.

| Módulo | Status na `develop` | Dados/comportamento |
|---|---|---|
| Visão geral | Mergeado | Servidor, configuração real, totais de painéis/botões |
| Comunidade | Mergeado | Painéis de cargos por reação, button roles, endpoints de canais/cargos |
| Segurança | Mergeado | Regra de acesso do painel e exigência de CSRF (automod é §6.4) |
| Engajamento | Mergeado | Boas-vindas/despedida reais da configuração do servidor |
| Registros | Mergeado | Últimos 50 eventos de auditoria daquele `guild_id` |
| Conta | Mergeado | Usuário da sessão + servidor selecionado |
| Moderação | **Preparado local** (`not_implemented` na develop) | §6.4 |
| Suporte | **Preparado local** (`not_implemented` na develop) | §6.5 |
| Conteúdo | **Preparado local** (`not_implemented` na develop) | §6.6 |
| Voz | **Preparado local, só configuração** | §6.7 |
| Plano | Planejado (`subscription: null` + catálogo) | §13 |

Configuração do servidor (`GET /api/guilds/<id>`,
`PUT /api/guilds/<id>/config`): prefixo de comando, comandos ligados,
resposta a menção, toggles (cargos por reação, boas-vindas, despedida),
canais/textos/cor/imagem dos embeds de entrada/saída. Validação de
tamanho/formato no domínio; campo desconhecido ou payload vazio → 400.
Canais e cargos para seletores: `GET .../channels` e `GET .../roles`
(sem `@everyone`), via REST do Discord com o token só no back-end.

**Aceite:** admin de um servidor não lê nem escreve em outro; módulo sem
back-end mostra estado vazio honesto; salvar reflete no bot sem restart.

## 5. Administração do time e RBAC

### 5.1 Login do time — Mergeado

- Usuário/senha individuais (sem senha compartilhada), senha só como
  hash PBKDF2-HMAC-SHA256 com salt por usuário (mínimo 12 caracteres),
  verificação em tempo constante, bloqueio temporário após tentativas
  erradas repetidas (429) e resposta idêntica para usuário inexistente e
  senha errada (401). Sessão admin curta em cookie assinado HttpOnly +
  CSRF, separada da sessão SSO do usuário.
- Alternativa: ID Discord em `SOPHIA_ADMIN_USER_IDS` entra pelo SSO com
  perfil `admin`. Variável vazia = ninguém acessa a área do time.
- Primeiro usuário e gestão emergencial pela CLI `panel-admin`
  (create/list/reset-password/disable/enable/delete), senha por prompt
  oculto. Recuperação de senha por e-mail/SMS/WhatsApp é **planejada**
  (card `naLYwcFG`).
- **Pendente operacional:** confirmar usuários `michel`/`nones`
  (perfil operator) e login `cleo` na VM.

### 5.2 CRUD de usuários, perfis, permissões e funcionalidades — Mergeado

- Rotas `GET|POST /api/admin/users|profiles|permissions|features` e
  `PUT|DELETE /api/admin/<coleção>/<usuário-ou-código>`, mutações com
  CSRF e auditoria. Exige a funcionalidade `users.manage`.
- Guardas: ninguém exclui a si mesmo nem o último usuário ativo com
  `users.manage`; código de perfil/permissão/funcionalidade é imutável;
  item em uso não pode ser excluído; senha em branco na edição mantém a
  atual; hash/senha nunca aparecem em resposta.
- RBAC efetivo = união das funcionalidades ativas das permissões ativas
  do perfil, valendo na requisição seguinte. Perfis semeados: `admin`,
  `operator`, `auditor`, `viewer`, `developer`, `project_manager`
  (catálogo em `bot/registry.py`, semeado quando vazio; `rbac-seed` na
  CLI). Esconder seção na tela não é autorização. Hoje só três
  funcionalidades têm conferência real em rota (`dashboard.view`,
  `events.view`, `users.manage`); as demais do catálogo são cadastro
  sem enforcement ainda.
- O modelo empresa/categoria/menu/subfuncionalidade/token (§3.5) estende
  este RBAC; na `develop` ele ainda não existe.

### 5.3 Dashboard e auditoria do time — Mergeado

- `GET /api/admin/overview` (`dashboard.view`): painel (uptime,
  requisições, 5xx), sonda REST do bot (prova token/rede e conta
  servidores; não prova o Gateway), backend de persistência sem revelar
  URI, totais e eventos recentes. Falha da sonda degrada, não quebra.
- `GET /api/admin/events` (`events.view`): quem fez o quê, quando e em
  qual servidor; filtros por ação/`guild_id`, limite 1–500. Detalhes são
  sanitizados (chaves de token/segredo/senha/cookie descartadas, textos
  truncados); falha ao auditar não derruba a operação.
- **Limites:** eventos do bot (comandos/reações/membros) ainda não entram
  nesta auditoria; sem retenção automática (arquivamento manual).

## 6. Bot no Discord

### 6.1 Gateway, comandos e menções — Mergeado

- Processo do bot (`python -m mabgeek_discord bot`, `--check` para
  diagnóstico) com presença configurada e intents mínimas: mensagens,
  conteúdo de mensagem (ler comando em servidor), reações e membros
  (privilegiada, §6.3). Sem a intent de membros, sobe sem eventos de
  entrada/saída e avisa no log (fallback), em vez de não subir.
- Comandos por prefixo configurável por servidor (padrão `!`):
  `!ping`, `!status`, `!help`; comandos podem ser desligados por
  servidor; menção à Sophia responde a mensagem configurada, se houver.
  Slash commands ainda **não** existem (planejado; o convite já pede o
  escopo de comandos de aplicação).
- Saúde do bot: presença no Discord, log e `!ping` (o bot não expõe
  HTTP). Erro de permissão/canal apagado é registrado, sem derrubar o
  processo. Detalhe: [bot-online.md](bot-online.md).

### 6.2 Cargos por reação e por botão — Mergeado

- **Reação:** admin monta painel no painel web (canal, embed, modo,
  pares emoji→cargo, até 20 pares), salva e publica; a Sophia posta o
  embed (ou usa mensagem existente por ID) e adiciona as reações na
  ordem. Modos: `normal`, `unique` (exclusivo: dar um tira os outros do
  painel), `binding`, `verify`, `drop`, `reversed`. Eventos *raw*
  funcionam fora do cache e após restart; reações de bots são ignoradas;
  toggle por servidor desliga sem apagar painéis. Excluir o painel no
  site não apaga a mensagem no Discord.
- **Botão:** `PUT /api/guilds/<id>/button-roles` e botões com
  `custom_id` `sophia:role:<slug>` alternam o cargo com resposta
  efêmera. Menu suspenso de cargos ainda é **planejado**.
- **Pré-requisitos:** Gerenciar cargos + cargo da Sophia acima dos cargos
  alvo; a Sophia não cria cargos. **Pendente:** teste real do modo
  `unique` no servidor (ex.: `#customizações`) e publicação só após
  aprovação do Sr. Cléo. Detalhe: [reaction-roles.md](reaction-roles.md).

### 6.3 Boas-vindas e despedida — Mergeado

- Embed por evento, cada um com canal, título, descrição, cor e imagem
  próprios, configurados por servidor; variáveis `{usuario}`, `{nome}`,
  `{servidor}`, `{membros}`; foto do membro como miniatura. Silêncio
  quando desligado, sem canal ou evento de bot. Padrões desligados e sem
  canal (nada de spam em servidor alheio).
- Exige **Server Members Intent** ligada no portal (pendente de
  confirmação na VM) e permissão de ver/enviar/incorporar no canal.
  Detalhe: [member-events.md](member-events.md).

### 6.4 Moderação e automod — Preparado local

Na `develop`, o módulo é `not_implemented`. A cópia local preparada
(141 testes, sem push) especifica e implementa:

- Configuração por servidor persistida (padrão desligado), RBAC por
  `guild_id`, CSRF nas escritas, validação estrita (400) e auditoria.
- **Automod no bot:** palavra bloqueada, convite de outro servidor,
  links e spam de menções → apagar/advertir e registrar caso.
- **Ações manuais:** `warn`, `note`, `timeout`, `kick`, `ban` com motivo;
  timeout/kick/ban são executados pelo bot **antes** de registrar o caso
  (falha no Discord não vira caso falso). Convite passa a pedir
  Expulsar/Banir/Moderar membros, sem Administrator.
- **Ainda planejado mesmo após esse push:** tempban, purge, slowmode,
  lock/unlock, blacklist, anti-raid/anti-nuke, automod de
  caps/flood/imagens e histórico pesquisável completo (MVP 35 itens
  14–21). Sem teste real no Discord até aqui.

### 6.5 Suporte (tickets) — Preparado local

- Fila de tickets por servidor: categorias configuráveis, prioridade,
  status e responsável, persistidos com RBAC/CSRF/auditoria.
- **Planejado:** painel de abertura por botão/menu no Discord, claim,
  transcript, fechamento por inatividade, avaliação 1–5, formulários
  com aprovação e ticket com IA (MVP 35 itens 22–24; épico C).

### 6.6 Conteúdo: embeds, anúncios e agendamento

- **Gerador de embeds web — Mergeado (fases 1–3):** ferramenta
  autocontida (`embed-generator/`) com preview ao vivo, validações dos
  limites do Discord, envio via webhook, copiar/baixar/importar JSON,
  botões/menus, templates com variáveis, agendamento **local** (só com a
  página aberta) e Components V2. URL de webhook é segredo: não é salva
  nem exportada. Da fase 4, o **comando de embed** foi entregue:
  `!embed Título | Descrição | cor: #RRGGBB | imagem: URL | rodapé:
  texto | campo: Nome=Valor` e `/embed` publicam embed único no canal,
  só para quem gerencia mensagens/servidor; editor visual no painel
  segue planejado. Detalhe: [embed-generator.md](embed-generator.md).
- **Toggle de comandos por servidor — Mergeado:** catálogo real do bot
  (`ping`/`status`/`help`/`embed`) em `GET /api/guilds/<id>/commands` e
  liga/desliga por comando em `PUT` (sessão+CSRF+RBAC), persistido por
  `guild_id` em `disabled_commands`; o bot respeita na execução.
  Contrato em [backend-frontend.md](backend-frontend.md).
- **Anúncios — Preparado local:** rascunho/agendamento persistido por
  servidor, aprovação opcional e publicação manual como **embed única**
  da Sophia (texto + imagem no rodapé + linha lateral na cor da
  identidade). Sem executor automático do agendamento nesta etapa.
- **Planejado:** postar embed no canal escolhido pelo painel (card
  `8kfcb19o`), comandos
  personalizados/respostas automáticas e agendamento 24h no servidor.
  A embed única pedida pelo Sr. Cléo deve ser testada em canal de testes
  antes do canal definitivo.

### 6.7 Voz — Preparado local (só configuração)

- Configuração persistida de canais temporários por servidor, declarada
  honestamente como `config_only`: **não** cria canal automaticamente.
- **Planejado:** call temporária “crie a sua” (dono, limite, trancar,
  renomear), XP por voz e regras de separação. Gravação de call só com
  consentimento explícito, retenção curta e decisão jurídica prévia.

### 6.8 Engajamento, cargos avançados e utilidades — Planejado

Sem código na `develop` nem nas cópias locais, especificados no backlog
(épicos C–I) e no MVP 35: registro/verificação com cargo, cargo
automático na entrada, cargos temporários, VIP Booster, sugestões e
enquetes, níveis/XP com rank e cargo por nível, economia básica
(saldo/daily/loja de cargos), sorteios, missões, roleta, reputação,
pontuação de staff, formulários, recrutamento por convite, decorações
de avatar, backup/template do **próprio** servidor, assistente de IA,
pacotes FiveM/Free Fire (sem custódia de dinheiro). Cada um entra por
jornada, com história validada pelo Michel, card, PR, testes e docs.

## 7. CLI e MVP somente leitura (sync)

- **CLI — Mergeado:** `guilds`, `channels`, `messages`, `download`,
  `sync`, `bot`, `invite-url`, `panel`, `panel-admin`, `rbac-seed` e
  `publish-patch-notes` (ver §12). Token só por ambiente; `--check`
  mostra configuração sem revelar valor de segredo.
- **Sync — Mergeado:** lista servidores/canais, lê mensagens recentes e
  baixa anexos organizados em pasta local (ex.: pasta sincronizada do
  Dropbox) ou direto na API do Dropbox com token por ambiente; recortes
  por servidor/canal e limite de mensagens. É **somente leitura**: não
  posta, não apaga, não altera o servidor.
- **Limites/pendências:** destino Dropbox definitivo a definir; retenção
  e privacidade do conteúdo baixado são responsabilidade do operador
  (dado de comunidade não entra no repositório). Detalhe:
  [mvp-readonly.md](mvp-readonly.md).

## 8. Persistência e modelo de dados

- **Backends — Mergeado:** MongoDB, relacional (SQLite/PostgreSQL) ou
  híbrido (documentos no Mongo, tabulares no relacional), com **JSON
  local como reserva** da VM atual. Escolha só por variáveis de ambiente
  (`SOPHIA_STORAGE_BACKEND`, `SOPHIA_MONGODB_URI`,
  `SOPHIA_MONGODB_DATABASE`, `SOPHIA_DATABASE_URL` e arquivos JSON);
  drivers opcionais com import preguiçoso; bot e painel apontam para o
  mesmo backend. Escrita JSON atômica e recarregada a cada operação.
- **Dados:** configuração por servidor, painéis de reação, botões de
  cargo, cadastros/RBAC, usuários de administração (só hash), sessões,
  estado do usuário, auditoria, templates e agendamentos — coleções/
  tabelas homônimas, chaveadas por `guild_id` quando são da comunidade.
  No relacional, `id` + `guild_id` indexável + `payload` JSON do
  agregado; tabelas criadas na subida (`CREATE TABLE IF NOT EXISTS`),
  sem migração manual nesta etapa.
- **MER/modelo:** proposta em [data-model.md](data-model.md) (MER,
  coleções, índices, validadores, migração do JSON); scripts idempotentes
  em `deploy/mongodb/`. **Decisão em aberto:** MER/SGBD definitivo com
  Cléo Gomes e Michel (card `n7cjaybM`).
- **Backup/restauração:** requisito de produção (backup fora da máquina
  e restauração testada) ainda **não** atendido na VM local; entra com a
  nuvem (§15). Sessões têm TTL no Mongo; estado do usuário não expira
  com a sessão.

## 9. Segurança e privacidade

- **Segredos:** só em `.env`/cofre/Parameter Store (planejado), nunca em
  código, documento, card, chat, print ou log; rotação imediata se
  exposto. Variáveis aparecem nesta especificação só pelo nome.
- **Painel:** cookie HttpOnly assinado, CSRF em toda escrita, cabeçalhos
  de segurança/CSP, limite de corpo, erros genéricos ao cliente,
  autorização conferida no back-end em cada rota. HTTPS com proxy
  reverso e cookie `Secure` são requisito da hospedagem definitiva
  (hoje é VM/localhost).
- **Bot:** permissões mínimas, sem Administrator; hierarquia de cargos
  conferida na operação; intents mínimas e privilegiadas só as
  necessárias (conteúdo de mensagem e membros).
- **Time:** 2FA nas contas, acesso mínimo por ferramenta, usuário de
  administração individual com RBAC, auditoria sanitizada (§5.3).
- **Privacidade/LGPD:** guardar só o necessário (configuração por
  servidor, IDs e dados de trabalho do time); exemplos e testes com
  dados fictícios; quem sai do time perde acessos e é desativado;
  retenção de auditoria e política explícita são pendência antes de
  escalar/vender. Checklist completo em [security.md](security.md).
- **Incidente:** conter (rotacionar/desativar), investigar pela
  auditoria/logs, corrigir por PR com teste e registrar em card sem
  colar segredo.

## 10. Observabilidade: monitoramento, logs e auditoria

- **Mergeado:** `GET /healthz` (saúde do processo do painel) e
  `GET /metrics` em formato Prometheus (requisições por método/rota
  normalizada/status, duração, uptime; IDs viram `{id}`, sem token nem
  corpo). Token opcional do `/metrics` por ambiente. Stack separada com
  Prometheus, Grafana (dashboard provisionado), Alertmanager e
  blackbox-exporter, portas só em `127.0.0.1` na VM.
- **Alertas:** painel fora, probe falhando, 5xx alto e exportador fora.
  Por padrão o Alertmanager **não** envia para fora; destino externo
  (Slack/e-mail) é configuração de operação com segredo fora do Git.
- **Limites:** métricas em memória zeram no restart (counter reset
  normal); bot sem HTTP (presença/log/`!ping`); teste real depende de
  subir a stack na VM. Detalhe: [monitoring.md](monitoring.md).

## 11. Qualidade e processo de desenvolvimento

- **Git Flow + design patterns** aprovados: `feature/*` → PR →
  `develop`; `release/*` → homologação → `main`; hotfix com retorno à
  `develop`. Commits convencionais, PR pequeno, revisão do TL, card no
  Trello classificado por jornada (template do BACKLOG, URGENTE só para
  prioridade alta) e documentação no mesmo PR. Regra do Nones
  (2026-12-16): bloqueio é **label `BLOCK`** — a coluna Bloqueados foi
  removida e o cartão fica na lista com o registro do bloqueio; cartão
  a partir do PRIORIZADO precisa de responsável (wiki Metodologia de
  Projetos — Kanban §4.7).
- **Testes:** suíte Python sem rede (fakes, SQLite temporário, coleção
  Mongo falsa), testes do gerador de embeds (JS/Python) e checagem de
  tipos do front. Regra de domínio nova sem teste não aprova.
- **CI — Mergeado:** GitHub Actions em PR e push para `develop`/`main`
  (testes, varredura de segredos, artefato da baseline); SonarQube/
  SonarCloud opcional, pulado sem o secret, sem quebrar o CI. Projeto/
  token do Sonar ainda não confirmados.
- **Proteção formal de branches** `main`/`develop` (PR + aprovação +
  checks, sem force push) é pendência de admin (card `ITA5slQE`).

## 12. Patch notes e comunicação de atualização

- **Mergeado (PR nº 34):** [patch-notes.md](patch-notes.md) em linguagem
  de equipe/cliente, preenchido **a cada merge na mesma entrega** junto
  do CHANGELOG; sem entrada, o revisor bloqueia o merge.
- **Publicação:** `publish-patch-notes` posta a entrada mais recente
  como embed única no canal de atualizações do servidor da Sophia
  (`--dry-run` confere sem rede/segredo). **Pendente operacional:**
  configurar `SOPHIA_UPDATES_CHANNEL_ID` no `.env` e dar à Sophia
  permissão de enviar mensagens e incorporar links nesse canal.

## 13. Planos, assinatura e comercial — Planejado, com divergência aberta

- **Estado no código:** módulo `plano` devolve `subscription: null` +
  catálogo; não há cobrança, trial, limite por plano nem self-service.
- **Divergência de preços (decisão do Sr. Cléo, não do TL):**
  - definido em 2026-12-15: **R$ 29,90/mês ou 12× R$ 25,90** no anual,
    configuração assistida negociada à parte (é o catálogo que o
    back-end devolve hoje);
  - apareceu no painel/PR nº 31 e na especificação UX da Rebeca
    (`docs/especificacao-ux-sophia.md`, em PR aberto): **Premium Básico
    R$ 34,99** e **Premium Completo R$ 59,99**;
  - planejamento anterior fala em planos Free/Pro com limites e trial.
  Nenhum dos três recortes foi reconciliado; esta especificação **não
  escolhe preço**. Até a decisão, tela e catálogo devem ser tratados
  como proposta, não como oferta.
- **A especificar/decidir antes de cobrar:** provedor de pagamento
  (Pix/cartão), trial, carência/avisos de inadimplência (o fluxo de
  revogação do painel por inadimplência está desenhado no DAS §5.5.4, sem
  código), limites por plano e por servidor, emissão/renovação do token
  (§3.5) ligada ao pagamento, termos/contrato, página de vendas e status. White-label (bot do
  cliente) é épico posterior, com isolamento por cliente.
- **Meta registrada:** máximo de funcionalidades da Loritta via matriz
  comparativa aprovada, para começar a vender no **fim de janeiro de
  2027**; o recorte do MVP de 35 funcionalidades (§14) aguarda revisão
  do Michel e aprovação do Sr. Cléo.

## 14. Roadmap funcional: MVP 35, jornadas e épicos

- **MVP 35 (proposta):** o mínimo para um servidor entrar, configurar,
  moderar, atender e reter sem outro bot — janela principal, SSO,
  onboarding, empresa/token, painel, boas-vindas/despedida,
  verificação, cargos (automático, reação, botão/menu, temporário,
  booster), moderação (warn, timeout, kick/ban, purge/slowmode/lock),
  automod, blacklist, anti-raid básico, tickets e formulários, embeds
  e agendamento, comandos personalizados, sugestões/enquetes, XP,
  economia básica, call temporária, logs por categoria, assinatura e
  recuperação de senha. Parte já está mergeada (§§2–8), parte preparada
  local (§6.4–6.7) e o resto é backlog. Trocar um item exige tirar
  outro para continuar 35. A Rebeca publicou no PR nº 31 o **mapa das
  35 funcionalidades** (`docs/mapa-35-funcionalidades.md`, em PR aberto)
  e 5 telas novas (Sugestões, Enquetes, Lembretes/Aniversários,
  Verificação/Antirraid e Ranking de XP), testes 27/27; o mapa é fonte
  do front, sem duplicar aqui, e a **lista oficial das 35 segue a
  validar** pelo Michel/Sr. Cléo.
- **Jornadas:** desenvolvimento orientado a jornada (sprint → jornadas →
  atividades do início ao fim). Jornada 1 (primeiro acesso) em
  refinamento com o Michel; Rebeca criou 16 cards de jornada no BACKLOG
  (página principal, login/sessão, servidores, painel, Premium,
  auditoria, comandos, comunidade, moderação, XP, alertas sociais,
  eventos/loja, conta/sessões) para o Michel transformar em épicos e
  histórias. Próximas jornadas rascunhadas: pagar/renovar sozinho,
  configurar sem ajuda, servidor protegido, comunidade atendida.
- **Épicos A–I (BACKLOG):** A fundação comercial · B moderação/segurança
  · C suporte/comunidade · D cargos · E engajamento/economia · F voz ·
  G FiveM · H Free Fire · I personalização/utilidades. Só item marcado
  MVP na reunião vira card próprio; o resto espera a vez.
- **Referências:** Nix, Loritta, Carl-bot e Dyno orientam UX e lista de
  funcionalidades; nada de código, asset, texto ou identidade copiados.

## 15. Ambientes, pipelines, GMUD e hospedagem

- **Decisão de hospedagem:** o Sr. Cléo definiu que a Sophia roda
  **tudo na AWS, nada na máquina dele** (recado registrado em
  2026-12-16). A VM local atual (Docker Compose, porta 8000, segredos
  só no `.env` da VM, atualização por `git pull`/timer) é apenas o
  **estado transitório** até a subida; não é a hospedagem definitiva.
  Pacote EC2 do Paulo validado localmente (Compose + Caddy HTTPS,
  bootstrap sem SSH, deploy/backup/rollback, OIDC/SSM), mas a **nuvem
  não está no ar**: aguardando confirmação do plano AWS — IAM com MFA,
  role OIDC do repositório, região/tamanho/Elastic IP, domínio
  `dash.sophia.com.br`/DNS, segredos no Parameter Store, esteiras com
  deploy desligado e GMUD aprovado. Não registrar domínio antes de
  validar grafia/registro/pagamento, nem desligar a VM antes de
  validar a nuvem. Avanço em 2026-12-16: EC2 de **homologação criada**
  na AWS (t3.small, Elastic IP associado, portas 80/443 + SSM), mas a
  homologação **ainda não subiu** — URL inválida aguardando bootstrap
  Docker Compose/Caddy e domínio/DNS (proposta
  `dash-hml.sophia.com.br`).
- **Pipelines — Mergeado (PR nº 37), deploy real desligado:** teste =
  CI em PR/push sem deploy; desenvolvimento = merge na `develop`;
  homologação = `release/**`/tag rc/manual para validação; produção
  **blue/green** = deploy na cor inativa, healthcheck/smoke sem
  tráfego, aprovação no Environment `production`, troca de upstream no
  Caddy, cor anterior mantida e workflow manual de rollback. Gate
  `SOPHIA_DEPLOY_ENABLED`, OIDC+SSM sem SSH/chave longa, trava de
  concorrência, bot só na cor ativa, banco compartilhado entre cores e
  isolado nos demais ambientes. Workflows versionados em
  `deploy/github-actions-*.yml` (integração sem permissão de workflows):
  admin copia para `.github/workflows/` na ativação. Detalhe em
  [pipelines.md](pipelines.md), sem duplicar aqui.
- **GMUD como gate:** artefato do Paulo em
  `docs/gmud/gmud-esteiras-sophia.md`, aguardando aprovação de Sr. Cléo,
  Nones e TL. **Sem GMUD aprovado, não se ativa deploy em produção.**
  Junto dele, o Paulo publicou na `develop` o GMUD fácil e a proposta
  de janelas de subida estilo Spotify em
  `docs/gmud/gmud-facil-janelas-subida-sophia.md`, também aguardando
  validação de Sr. Cléo, Nones e TL.
- **Docker/systemd — Mergeado:** Compose sobe bot, painel, MongoDB e
  PostgreSQL com healthchecks; alternativa systemd com timer de
  atualização na VM. Guias em [docker.md](docker.md) e
  [vm-guide.md](vm-guide.md).

```mermaid
flowchart LR
    PR[PR feature] --> T[Teste: CI]
    T -->|merge develop| DEV[Desenvolvimento]
    DEV -->|release/rc| H[Homologação]
    H -->|validação + GMUD| BG{Produção blue/green}
    BG -->|deploy cor inativa + smoke| AP[Aprovação]
    AP -->|troca no Caddy| LIVE[Cor ativa]
    LIVE -.->|rollback manual| OLD[Cor anterior]
```

## 16. Escala e requisitos não funcionais

- **Meta:** 1 milhão de usuários simultâneos/alcançados (requisito do
  Dohko). **Hoje não está apta:** bot em processo único sem sharding,
  bancos locais/VM, sem cache/filas, hospedagem local. A base ajuda:
  camadas/Ports & Adapters e dados chaveados por `guild_id` (eixos Y/Z
  bons; X limitado).
- **Plano por gatilhos medidos** ([scalability.md](scalability.md)):
  produção sólida (~10 mil: nuvem/HTTPS, bancos gerenciados, sessões
  compartilhadas, verificação do bot/intents, backup testado) → escala
  horizontal (~100 mil/milhares de guilds: sharding do Gateway, réplicas
  do painel, cache, filas, pool) → grande escala (~1 milhão: clusters
  de shards, Mongo sharded por `guild_id`, réplicas de leitura, workers,
  testes de carga e plantão). Não pular etapa por vaidade nem esperar
  quebrar: gatilho é sinal antecipado.
- **Desempenho/disponibilidade:** sem SLO numérico aprovado ainda —
  definir com Sr. Cléo/Nones antes de vender (latência do painel,
  disponibilidade do bot, janela de manutenção). Até lá, healthcheck,
  smoke e rollback blue/green são o critério operacional.
- **Observabilidade:** §10 hoje; em escala, métricas por shard/fila,
  alertas externos e plantão definido.
- **Backup/rollback:** backup fora da máquina + restauração testada é
  requisito de produção pendente; rollback de aplicação é a cor
  anterior do blue/green; rollback de dados exige o backup.
- **Acessibilidade/i18n:** front novo com tema claro/escuro, PT-BR/EN/ES
  e navegação acessível (PR nº 31); painel atual é pt-BR.

## 17. Fora de escopo explícito

Não fazer, nem como “atalho” comercial:

- Selfbot, captura/uso de token de conta de usuário, conta em call 24h,
  limpador de DM em massa, Rich Presence na conta de outra pessoa.
- Clonar servidor de terceiros (backup/template só do **próprio**
  servidor, com permissão).
- Streaming de filmes/séries ou conteúdo sem direito de exibição.
- Apostas/jogos com custódia de dinheiro, Pix de premiação sem provedor
  e decisão jurídica, revenda que viole termos de terceiros.
- Gravação de call sem consentimento explícito de todos e retenção
  definida.
- Qualquer funcionalidade que viole os Termos do Discord ou a lei, e
  qualquer cópia de código/assets de Loritta, Carl-bot, Dyno ou Nix.

Alternativas legítimas registradas: bot oficial + OAuth2, blacklist
própria e anti-raid por comportamento, filas/mediadores sem custódia,
watch party com links oficiais.

## 18. Matriz de rastreabilidade

PRs nº 1 e nº 23 foram fechados como substituídos. “Card” só aparece
quando o link é conhecido; ausência de link não significa ausência de
card — significa conferir no board antes de criar duplicado.

| Funcionalidade | Código | Doc | PR | Card | Teste | Status |
|---|---|---|---|---|---|---|
| Arquitetura em camadas/DAS | `src/mabgeek_discord/` | [architecture.md](architecture.md) | 21, 27 | — | suíte inteira | Mergeado |
| Janela principal/painel novo (TS) | front da Rebeca | [backend-frontend.md](backend-frontend.md); `docs/especificacao-ux-sophia.md` (no PR 31) | 31 | jornadas da Rebeca | testes do PR 31 (26/26) | PR aberto |
| Convite multi-servidor | `bot/invite.py`, `bot/guilds.py` | [multi-server.md](multi-server.md) | 12 | — | `test_multi_guild.py` | Mergeado |
| SSO Discord | `sso/` | [sso-discord.md](sso-discord.md) | 9, 32, 33 | — | `test_sso.py` | Mergeado |
| Sessão rolante/breadcrumb/estado | `panel/sessions.py`, `panel/service.py` | [backend-frontend.md](backend-frontend.md) | 33 | `ZsB6pGNL` | `test_persistent_session.py` | Mergeado |
| Favoritos | `panel/service.py` | [backend-frontend.md](backend-frontend.md) | 35 | conferir no board | `test_frontend_backend.py` | Mergeado |
| Sessões/dispositivos | `panel/app.py`, `panel/sessions.py` | [backend-frontend.md](backend-frontend.md) | 36 | conferir no board | `test_session_management.py` | Mergeado |
| Empresa/token rolante | cópia local `sophia-token-hoje` | Jornada 1 (prefácio); DAS §5.5 | — | [hm7JHtnK](https://trello.com/c/hm7JHtnK), [TNA5UJkE](https://trello.com/c/TNA5UJkE) | 136 locais | Preparado local |
| Gateway AWS + token OS/campanha + inadimplência + persistência comercial | — | DAS §5.5 | — | conferir no board | — | Desenho/plano |
| Módulos do painel (6 reais) | `panel/frontend.py` | [backend-frontend.md](backend-frontend.md) | 32 | `pN95oMvS` | `test_frontend_backend.py` | Mergeado |
| Admin do time + RBAC CRUD | `panel/app.py`, `bot/registry.py` | [admin-area.md](admin-area.md) | 22, 30 | — | `test_admin_area.py`, `test_admin_crud.py`, `test_registry.py` | Mergeado |
| Bot Gateway/comandos | `bot/adapter.py`, `bot/service.py` | [bot-online.md](bot-online.md) | 11 | — | `test_bot.py` | Mergeado |
| Cargos por reação/botão | `bot/reaction_roles.py`, `bot/roles.py` | [reaction-roles.md](reaction-roles.md) | 16 | [DBTR0zxV](https://trello.com/c/DBTR0zxV) | `test_reaction_roles.py` | Mergeado |
| Boas-vindas/despedida | `bot/member_events.py` | [member-events.md](member-events.md) | 17 | [SdPDJUgr](https://trello.com/c/SdPDJUgr) | `test_member_events.py` | Mergeado |
| Moderação/automod | cópia local `sophia-mvp-modulos` | texto do card local | — | texto pronto, não criado | 141 locais | Preparado local |
| Suporte/tickets (fila) | cópia local `sophia-mvp-modulos` | texto do card local | — | texto pronto, não criado | 141 locais | Preparado local |
| Conteúdo/anúncios | cópia local `sophia-mvp-modulos` | texto do card local | — | [8kfcb19o](https://trello.com/c/8kfcb19o), [PNfpdZVU](https://trello.com/c/PNfpdZVU) | 141 locais | Preparado local |
| Voz (configuração) | cópia local `sophia-mvp-modulos` | texto do card local | — | texto pronto, não criado | 141 locais | Preparado local |
| Gerador de embeds | `embed-generator/` | [embed-generator.md](embed-generator.md) | 6, 8 | — | `embed-generator/tests/` | Mergeado |
| CLI/sync somente leitura | `cli.py`, `mvp/` | [mvp-readonly.md](mvp-readonly.md) | 10 | [rf7TV4vq](https://trello.com/c/rf7TV4vq) | `test_mvp.py`, `test_cli.py`, `test_client.py` | Mergeado |
| Persistência Mongo/SQL/JSON | `bot/storage.py`, `bot/registry.py` | [database.md](database.md), [data-model.md](data-model.md) | 17, 24 | [n7cjaybM](https://trello.com/c/n7cjaybM) | `test_storage.py` | Mergeado |
| Planos/assinatura | `panel/frontend.py` (catálogo) | §13 desta especificação | 32 | épico A | `test_frontend_backend.py` | Planejado |
| Patch notes/publicação | `patch_notes.py` | [patch-notes.md](patch-notes.md) | 34 | conferir no board | `test_patch_notes.py` | Mergeado |
| Monitoramento | `panel/metrics.py`, `deploy/monitoring/` | [monitoring.md](monitoring.md) | 20 | — | `test_metrics.py` | Mergeado |
| CI/CD e Docker | `.github/workflows/ci.yml`, `deploy/` | [ci-cd.md](ci-cd.md), [docker.md](docker.md) | 18, 19 | — | CI do GitHub | Mergeado |
| Pipelines blue/green + GMUD | `deploy/github-actions-*.yml`, `deploy/pipelines/` | [pipelines.md](pipelines.md), [gmud](gmud/gmud-esteiras-sophia.md) | 37 | texto pronto local | `test_pipelines.py` | Mergeado, deploy desligado |
| Escala 1M | — | [scalability.md](scalability.md) | 28 | [mbUbYTsK](https://trello.com/c/mbUbYTsK) e outros | — | Planejado |
| MVP 35/épicos A–I/jornadas | — | §14 desta especificação | — | BACKLOG/EM REFINAMENTO | — | Planejado |
| Recuperação de senha | — | §5.1 | — | [naLYwcFG](https://trello.com/c/naLYwcFG) | — | Planejado |

## 19. Decisões registradas (resumo)

| Decisão | Onde está o detalhe |
|---|---|
| Monólito modular, Ports & Adapters, domínio puro | DAS ADR-01/02 |
| Stdlib no núcleo; `discord.py` só no Gateway | DAS ADR-03 |
| JSON como contrato e reserva; Mongo + relacional em produção | DAS ADR-04/05, [database.md](database.md) |
| SSO pelo Discord; sessão persistente rolante de 7 dias | DAS ADR-06, §3 |
| Permissões mínimas no convite, sem Administrator | DAS ADR-07, §2.2 |
| Git Flow + design patterns; PR revisado pelo TL | [development-standard.md](development-standard.md) |
| Não adotar CQRS agora; reavaliar com gatilhos | DAS ADR-11 |
| Keycloak só como referência; matriz de acesso própria | §3.5 (recomendação do Paulo) |
| Patch notes a cada merge, na mesma entrega | [patch-notes.md](patch-notes.md) |
| Produção blue/green com GMUD aprovado como gate | [pipelines.md](pipelines.md), §15 |
| TL assiste Sr. Cléo/time; implementação contínua é de desenvolvedor dedicado | pedido de mais um desenvolvedor ao Nones (2026-12-16) |
| Referências de UX sem copiar código/assets | DAS ADR-10, §17 |

## 20. Perguntas abertas e pendências, com dono

| # | Pergunta/pendência | Dono | Bloqueia |
|---|---|---|---|
| 1 | Preço e recorte de planos: R$ 29,90/12× R$ 25,90 × Premium 34,99/59,99 × Free/Pro? | Sr. Cléo | Cobrança e tela de planos |
| 2 | Revisão das histórias da Jornada 1, janela principal, MVP 35 e matriz Loritta × Sophia | Michel | Refinamento → desenvolvimento |
| 3 | MER/SGBD definitivo | Cléo Gomes + Michel | Modelo de dados oficial |
| 4 | Aprovar o GMUD das esteiras | Sr. Cléo, Nones, TL | Ativar produção |
| 5 | IAM com MFA, role OIDC, EC2/Elastic IP, domínio/DNS, segredos, copiar workflows | Paulo + Sr. Cléo (admin) | AWS no ar e deploy real |
| 6 | Merge do PR nº 31 (conflito CHANGELOG/patch notes, checks) | Rebeca + TL | Janela principal nova |
| 7 | Push/PR das cópias locais (token/empresa e módulos), reconciliadas com a `develop` atual | TL | Módulos e modelo de acesso no repo |
| 8 | `SOPHIA_UPDATES_CHANNEL_ID` + permissão no canal; usuários admin; Server Members Intent; testes reais na VM/Discord | Sr. Cléo, com passo a passo do time | Patch notes publicadas e validação real |
| 9 | Proteção formal de `main`/`develop`; convidar Nones ao GitHub; acessos de escrita; admin do repo para Paulo | Sr. Cléo/Nones | Processo e operação |
| 10 | Mais um desenvolvedor dedicado a features | Nones | TL focado em direção/revisão |
| 11 | Provedor de pagamento, termos, SLO, retenção/LGPD, destino Dropbox do sync, Sonar | Sr. Cléo/Nones/Michel/Paulo | Venda e produção |
| 12 | Cards dos PRs recentes no Trello e publicação da aba Wiki do GitHub | Time/TL | Registro completo |

### Lacunas conhecidas e inconsistências a corrigir

Registradas para ninguém vender o que ainda não existe; cada uma vira
card/PR próprio, não correção silenciosa nesta especificação:

- **Validação cruzada por servidor:** canal/cargo informados em
  configuração, botões e painéis são aceitos como ID válido sem conferir
  que pertencem àquele `guild_id`; publicar pode atingir canal de outro
  servidor onde a Sophia tenha permissão. Corrigir conferindo canal e
  cargo no servidor antes de salvar/publicar.
- **Botão de cargo legado global:** vínculo antigo sem `guild_id`
  aparece e alterna em todos os servidores, e o `custom_id` é único
  globalmente (slug não repete entre servidores). Migrar para chave por
  servidor.
- **Entidades sem uso:** `team_members`, `embed_templates` e
  `scheduled_messages` têm modelo/repositório, mas nenhuma rota ou
  serviço os usa; templates/agendamento reais seguem no navegador.
- **API sem chave pública, rate limiting próprio, paginação geral e
  versionamento de rota;** cliente Discord sem retry/backoff de rate
  limit e sem paginação histórica no sync.
- **Robustez:** leituras com filtro em memória, SQL como payload JSON
  sem índices/migrações, Mongo sem índices criados pelo código, JSON com
  lock só intra-processo, cache de servidores de 30 s que pode atrasar
  revogação de acesso, `/metrics` aberto se o token não for configurado
  e `/healthz` sem sondar bot/banco.
- **Blue/green com banco compartilhado** exige migração de esquema
  compatível com a cor anterior; rollback de cor não volta dados.
- **Documentos defasados:** README/BUILD descrevem fase antiga, versão
  da API/OpenAPI parada em 0.8.0, papéis e listas do Trello divergem
  entre documentos antigos e recentes, e a wiki resume (pode atrasar).
  Esta especificação e o código vencem; corrigir os demais em PR de
  documentação.

## 21. Glossário

| Termo | Significado |
|---|---|
| Guild | Servidor do Discord; `guild_id` é a chave de isolamento |
| SSO | Login único via OAuth2 do Discord (`identify`+`guilds`) |
| RBAC | Controle de acesso por perfil → permissões → funcionalidades |
| Token rolante | Acesso cuja validade (7 dias) renova a cada uso válido |
| Embed | Mensagem rica do Discord (título, texto, cor lateral, rodapé) |
| Reaction/button roles | Cargos dados/removidos por reação ou botão |
| Gateway | Conexão em tempo real do bot com o Discord (eventos) |
| GMUD | Gestão de Mudanças: artefato de aprovação da implantação |
| Blue/green | Duas cores de produção; sobe na inativa e troca o tráfego |
| Homologação | Ambiente de validação antes de produção |
| Patch notes | Notas de atualização legíveis, a cada merge |
| DAS | Documento de Arquitetura de Software |
| MER | Modelo entidade-relacionamento dos dados |
| Journey/jornada | Fluxo completo do usuário, do início ao fim |

## 22. Manutenção desta especificação

- Atualizar **no mesmo PR** de qualquer funcionalidade nova, mudança de
  status (PR aberto → mergeado, local → push) ou decisão que feche uma
  pergunta do §20. Status inflado é defeito de documentação.
- A v1 aguarda revisão do Michel (negócio) e do Sr. Cléo (arquitetura);
  ajustes dessa revisão entram como v1.1 com registro no CHANGELOG.
- Documentos relacionados: [README da documentação](README.md),
  [DAS](architecture.md), [API](api.md), [OpenAPI](openapi.yaml),
  [back-end × front-end](backend-frontend.md), [pipelines](pipelines.md),
  [escala](scalability.md), [segurança](security.md) e a
  [wiki](wiki/Home.md).
