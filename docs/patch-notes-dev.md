# Patch notes DEV — Sophia (baseline `develop` até o PR nº 49)

Documento pedido pelo Sr. Cléo em 2026-12-16 e registrado no Git: patch
notes do ambiente **DEV** na geração da baseline pessoal, com o que a
`develop` contém até o **PR nº 49 (commit `5b2fab1`)**. Consolida as
notas deixadas pelo Paulo (infra/ambientes) e pela Rebeca (front/UX),
com o complemento de back-end/bot (Dohko, Tech Leader).

> Este documento acompanha a baseline. A cada nova geração/promovação de
> ambiente, atualizar: data/hora da geração, commit/PRs incluídos, URL
> do ambiente, resultado do smoke check, limitações conhecidas e
> responsável pela subida. O histórico por merge continua em
> [`patch-notes.md`](patch-notes.md) e no `CHANGELOG.md`.

## Baseline

- **Branch:** `develop`
- **Até:** PR nº 49 — commit `5b2fab1`
  (`docs/referencia-oficial-telas`)
- **Gerado em:** 2026-12-16
- **Responsáveis:** Rebeca (front), Dohko (back-end/bot, Tech Leader),
  Paulo (infra/ambientes)
- **URL DEV:** a publicar na subida da instância DEV (não inventar;
  registrar aqui e em [`ambientes-urls.md`](ambientes-urls.md) após o
  smoke check)

## Front-end / UX (Rebeca)

- Front-end TypeScript completo (PR nº 31): janela principal (3 botões
  no centro, Entrar só autenticação/SSO Discord, **Painel de controle**
  → escolha do servidor → janela do cliente), tema claro/escuro,
  i18n PT-BR/EN/ES, especificação UX com 14 jornadas
  (`docs/especificacao-ux-sophia.md`) e mapa das 35 funcionalidades
  (`docs/mapa-35-funcionalidades.md`, lista oficial ainda a validar).
- Identidade visual aprovada (PR nº 47): artes versionadas em
  `frontend/assets/` (`sophia-identidade.svg`,
  `sophia-pagina-principal.svg`, `sophia-painel-cargos.svg`), marca e
  hero com a mascote ilustrada (sem emoji genérico), título em degradê
  rosa/roxo/ciano, sem métricas fictícias. Teste de identidade 38/38.
- Preços oficiais na landing (PR nº 48, decisão do Sr. Cléo em
  2026-12-16): **Premium Básico R$ 34,99 / Completo R$ 59,99**,
  substituindo a tabela anterior.
- Referência oficial das telas (PR nº 49,
  `docs/referencia-oficial-telas.md`): conferência do PR nº 47 contra
  a versão acumulativa das telas, divergências registradas e critério
  de pronto de tst/hml (validação tela a tela).
- Front ligado ao contrato real do back-end (PR nº 40): catálogo de
  comandos e toggle por `guild_id`, card de embed, canais de comandos
  (`mention_channel_id`), exclusão de painel de cargos por reação,
  sessão same-origin + CSRF, favoritos e sessões/dispositivos.

## Back-end (Dohko)

- Back-end Python em camadas (domínio, serviços, adaptadores/Ports &
  Adapters), dados isolados por `guild_id`, multi-servidor.
- API para o front (PR nº 32): `GET /api/frontend/bootstrap`,
  módulos por `guild_id` com RBAC (401/403/404), `demo:false` sempre,
  módulos sem back-end retornando `data:null` + `reason` (sem métrica
  fictícia como real). Contrato em `docs/backend-frontend.md`,
  `docs/api.md` e `docs/openapi.yaml`.
- Sessão persistente rolante de 7 dias (PR nº 33): SSO Discord só
  `identify`/`guilds` (nunca `scope=bot` no login), sessão no servidor
  (`panel_sessions`), tokens cifrados, hashes de sessão/CSRF, refresh
  automático, breadcrumb (Início > Painel de controle > servidor >
  módulo) e estado/preferências por usuário (`panel_states`).
- Favoritos (PR nº 35, `favorite_guild_ids`) e gestão de
  sessões/dispositivos (PR nº 36: listar/revogar sessões, revogar
  todas, equipe com `users.manage`, auditoria, IP só como hash).
- Painel + administração/RBAC com CRUD completo de
  usuários/perfis/permissões/funcionalidades; persistência
  MongoDB/relacional com JSON de reserva.
- Patch notes a cada merge (PR nº 34): `docs/patch-notes.md` +
  publicação como embed única no canal de atualizações
  (`publish-patch-notes`; falta configurar
  `SOPHIA_UPDATES_CHANNEL_ID` e permissão no canal).
- Especificação técnica v1 (PR nº 38,
  `docs/especificacao-tecnica.md`): 23 seções, matriz de
  rastreabilidade com status honesto, para revisão do Michel
  (negócio) e do Sr. Cléo (arquitetura).
- DAS v2.2 (PR nº 46, `docs/architecture.md` §5.5): **desenho/plano**
  de gateway AWS, gerenciador de token rolante, token por OS/campanha,
  revogação por inadimplência e persistência comercial — sem
  implementação nova; regras a conferir com o Michel.

## Bot Discord

- Bot Gateway multi-servidor, embeds, cargos por reação (modos
  `normal/unique/binding/verify/drop/reversed`, painel publica embed
  com reações), eventos de entrada/saída de membros.
- Comando de embed (PR nº 39): `!embed` e `/embed` (título, descrição,
  cor, imagem, rodapé, campos), só para quem gerencia mensagens/
  servidor, DM recusada.
- Toggle de comandos por `guild_id` (PR nº 39):
  `GET|PUT /api/guilds/<id>/commands` com sessão+CSRF+RBAC,
  `disabled_commands` respeitado em prefixo e slash, auditoria.
- Anti-spam (PR nº 39): menção só responde no `mention_channel_id` do
  servidor; ajuda completa só no canal de comandos, com cooldown de
  30s (`!help`/`/help`).
- Pendente de teste real no Discord/homologação: slash sync após boot
  do bot atualizado, cargos por reação, embed de boas-vindas/despedida,
  toggle/anti-spam e Server Members Intent.

## Infraestrutura e ambientes (Paulo)

- Esteiras (PR nº 37): teste = CI em PR/push sem deploy;
  desenvolvimento = merge na `develop`; homologação =
  `release/**`/tag `v*-rc*`/manual; produção blue/green = `main`/tag
  `vX.Y.Z`, deploy na cor inativa, healthcheck/smoke, aprovação no
  Environment `production`, troca de upstream no Caddy, rollback
  manual. Deploy real desligado (gate `SOPHIA_DEPLOY_ENABLED`,
  OIDC+SSM sem SSH/chave longa).
- Pipelines front/back separadas (PR nº 41) para dev/tst/hml, tst
  preparado/manual (dev → hml direto enquanto não há QAs).
- Workflows/Environments ativados (PR nº 44): 11 arquivos em
  `.github/workflows/`, Environments `frontend-*`/`backend-*`;
  faltam variáveis por Environment e bootstrap completo.
- Documento de ambientes e URLs (PR nº 43,
  `docs/ambientes-urls.md`): dev/tst/hml/prd-blue/prd-green, estado
  honesto por URL.
- Gate de produção (PR nº 45, decisão do Sr. Cléo): PRD exige
  aprovação de Michel (arquiteto de negócios) e do Sr. Cléo
  (arquiteto de soluções), além do GMUD aprovado
  (`docs/gmud/`). Produção segue desligada.
- tst/hml no gateway AWS republicados com a baseline até o PR nº 49;
  PRONTO depende de validação visual completa da Rebeca (painel
  logado, login/sessão/salvar atrás do gateway, paridade tela a tela
  contra `docs/referencia-oficial-telas.md`). DEV aguarda URL
  publicada.

## Limitações conhecidas nesta baseline

- Login/bot Discord dependem de credenciais reais por ambiente e de
  domínio/HTTPS definitivo (`dash.sophia.com.br` planejado); bot ainda
  não iniciado em tst/hml.
- Deploy automatizado com gate desligado; volumes tst/hml ainda
  precisam ser separados no Compose.
- Modelo empresa/token e módulos Moderação/Suporte/Conteúdo/Voz
  preparados localmente, ainda sem push/merge.
- Lista oficial das 35 funcionalidades, MER/SGBD e provedor de
  pagamento em aberto; cadastro público/self-service ainda não existe
  (emissão de token pela administração).
- PRD (blue/green) só com GMUD aprovado + aprovações de Michel e
  Sr. Cléo.

## Critérios de aceite da baseline DEV

1. Instância DEV sobe com a `develop` até o PR nº 49 (`5b2fab1`) ou
   commit posterior registrado aqui.
2. Smoke check: `/`, `styles.css`, `dist/app/app.js` e assets reais
   respondem 200; asset inexistente responde 404 (sem fallback HTML).
3. Landing com identidade aprovada e preços oficiais
   (R$ 34,99/R$ 59,99), paridade com a referência oficial das telas.
4. URL DEV publicada neste documento e em `docs/ambientes-urls.md`,
   com data/hora, commit e responsável pela subida.

## Breadcrumb de promoção (fonte única)

Exigência do Sr. Cléo (2026-12-16): **todo** o caminho da baseline é
registrado — do merge na `develop`, pela pipeline, até **cada**
promoção de ambiente, incluindo **prd-blue** e **prd-green** (mesma
coisa nos dois). Este documento é a fonte única desse breadcrumb; cada
promoção adiciona uma linha na tabela abaixo **na mesma entrega**,
sem apagar linhas anteriores.

Formato de cada registro:

| Campo | Conteúdo |
|---|---|
| Data/hora | `AAAA-MM-DD HH:MM -03` da promoção |
| Etapa | `merge develop` → `pipeline (CI)` → `dev` → `tst` → `hml` → `prd-blue`/`prd-green` |
| Commit/PR | SHA curto + PRs incluídos (ex.: `5b2fab1`, até PR nº 49) |
| Pipeline/run | Workflow + **run ID** e link do run no GitHub Actions, quando disponíveis (sem run, registrar `manual` + responsável) |
| Ambiente/URL | URL publicada do ambiente promovido |
| Smoke/validação | Resultado do smoke check e quem validou (ex.: Rebeca tela a tela) |
| Aprovações | Quem aprovou a promoção; em PRD, GMUD + Michel + Sr. Cléo |
| Responsável | Quem executou a subida/promoção |
| Limitações | Ressalvas honestas daquela promoção (ex.: sem HTTPS, bot não iniciado) |

Regras:

- **Versionamento:** o breadcrumb vive neste arquivo
  (`docs/patch-notes-dev.md`) no Git; cada promoção entra por PR para
  a `develop` (ou commit direto registrado no PR seguinte, se a
  promoção for urgente), com patch notes + CHANGELOG na mesma entrega.
- **Run IDs/links:** sempre que a pipeline rodar, registrar o run ID e
  o link (`https://github.com/mabgeek/sophia-assistente-mabgeek/actions/runs/<run_id>`);
  deploy manual registra comando/responsável em vez de run.
- **prd-blue/prd-green:** mesma baseline, mesmo breadcrumb — registrar
  cor promovida, cor anterior mantida para rollback, healthcheck/smoke,
  troca de upstream e aprovações (GMUD + Michel + Sr. Cléo). Sem essas
  aprovações, nenhuma cor de PRD é promovida.
- **Nada de URL inventada:** ambiente sem URL publicada entra como
  `a publicar`, com o responsável e o próximo passo.

### Registro do breadcrumb

| Data/hora | Etapa | Commit/PR | Pipeline/run | Ambiente/URL | Smoke/validação | Aprovações | Responsável | Limitações |
|---|---|---|---|---|---|---|---|---|
| 2026-12-16 17:11 -03 | merge develop | `5b2fab1`, até PR nº 49 | CI dos PRs nº 47–49; este documento: run [49903367538](https://github.com/mabgeek/sophia-assistente-mabgeek/actions/runs/49903367538) | `develop` | CI verde nos merges | Dohko (TL) | Dohko/Rebeca | — |
| 2026-12-16 17:16 -03 | promoção tst | `5b2fab1` | manual (gateway AWS) | http://sophia-gateway-2059247578.us-east-2.elb.amazonaws.com:8080/ | smoke `/`, `styles.css`, `dist/app/app.js`, assets e `/healthz` 200; asset inexistente 404 após correção | — | Paulo | sem HTTPS/domínio; bot não iniciado; validação visual da Rebeca pendente |
| 2026-12-16 17:16 -03 | promoção hml | `5b2fab1` | manual (gateway AWS) | http://sophia-gateway-2059247578.us-east-2.elb.amazonaws.com:8081/ | idem tst | — | Paulo | idem tst |
| — | promoção dev | `5b2fab1` (ou posterior registrado) | a registrar (run ID/link ou manual) | a publicar | a registrar | — | Dohko/Paulo | URL DEV ainda não publicada |
| — | promoção prd-blue | — | a registrar (run ID/link) | `dash.sophia.com.br` planejado | a registrar | GMUD + Michel + Sr. Cléo (pendente) | Paulo | PRD desligado até aprovações |
| — | promoção prd-green | — | a registrar (run ID/link) | `dash.sophia.com.br` planejado | a registrar | GMUD + Michel + Sr. Cléo (pendente) | Paulo | PRD desligado até aprovações |
