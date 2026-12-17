# Pipelines (esteiras) e ambientes da Sophia

Esteiras de **desenvolvimento, teste (tst), homologação e produção**
da Sophia, com produção em dois ambientes **blue** e **green**
(blue/green). Pedido do Dohko (Tech Leader) em 2026-12-16.

> **Pipelines separadas front-end x back-end (decisão do Sr. Cléo,
> 2026-12-16):** dev/tst/hml têm esteiras próprias de **front-end
> (responsável: Rebeca)** e de **back-end (responsável: Dohko)**,
> com gatilhos por caminho, CI próprio e GitHub Environment próprio.
> **Produção blue/green continua geral** (aplicação inteira), com o
> Paulo. O ambiente **tst fica preparado** (disparo manual), mas,
> sem QAs ainda, a promoção atual é **dev -> hml direto**. O domínio
> será solucionado nesta semana; até lá, homologação usa o endereço
> nativo da EC2 quando o bootstrap subir (sem prometer URL pública
> com HTTPS/OAuth completos sem domínio).

> **Estado em 2026-12-16: esteiras prontas, deploy real ainda
> desativado.** A AWS ainda não está no ar (faltam IAM com MFA do
> Paulo, role OIDC do repositório, região/tamanho do EC2, Elastic IP,
> domínio `dash.sophia.com.br`/DNS e segredos no Parameter Store).
> Por isso todos os workflows de deploy nascem com o gate
> `SOPHIA_DEPLOY_ENABLED` desligado: eles rodam, avisam que o deploy
> está desativado e **não alteram ambiente nenhum**. A Sophia continua
> rodando na VM local do Sr. Cléo até a ativação (ver
> [Ativação](#ativação-quando-a-aws-subir)).

> **GMUD é pré-requisito de produção.** O artefato de GMUD (Gestão
> de Mudanças) destas esteiras foi criado pelo Paulo e está
> versionado em
> [`docs/gmud/gmud-esteiras-sophia.md`](gmud/gmud-esteiras-sophia.md)
> (commit `e6988c3` na `develop`; pedido no Slack em 2026-12-16:
> <https://mabgeek.slack.com/archives/C0CSB38MXJ6/p1797428257626719>),
> com descrição/justificativa, ambientes, riscos, impacto, janela,
> plano de execução e responsáveis, validações/critérios de sucesso,
> rollback (incluindo volta à cor anterior), aprovações, comunicação
> e revisão pós-implantação. **Status: aguardando aprovação de
> Sr. Cléo, Nones e TL. Sem GMUD aprovado, não ativar deploy real em
> produção** — nem ligando o gate, nem trocando tráfego na mão.
> **Gate de produção (Sr. Cléo, 2026-12-16): ir para PRD exige também
> aprovação de Michel Piroutek (arquiteto de negócios) e do Sr. Cléo
> (arquiteto de soluções), além do GMUD aprovado.**

## Visão geral


## Gate DEV escopado por environment (2026-12-16)

Os jobs `prepare` dos workflows DEV declaram `environment: backend-development` / `frontend-development`, para ler `SOPHIA_DEPLOY_ENABLED=true` somente nesses environments. A variável de repositório permanece `false`, sem ligar tst/hml/prod. Dohko (`dohkoknightoflibra`) e Rebeca (`rebecagomes-ux`) são required reviewers dos dois environments DEV, restritos à branch `develop`.

```text
FRONT-END (Rebeca) — só frontend/**
feature/* ──PR──► CI front ──merge──► develop ──► frontend-development
release/* / tag v*-rc* ──► frontend-homologation   (tst: manual)
BACK-END (Dohko) — src/**, tests/**, pyproject, Docker/Compose
feature/* ──PR──► CI back ──merge──► develop ──► backend-development
release/* / tag v*-rc* ──► backend-homologation    (tst: manual)
PRODUÇÃO (Paulo, aplicação inteira)
main / tag vX.Y.Z ──► PRODUÇÃO cor inativa (blue OU green)
                      ──healthcheck+smoke sem tráfego──►
                      ──aprovação Environment production──►
                      troca de tráfego (Caddy) ──► cor nova ativa
rollback = trocar de volta para a cor anterior (ainda no ar)
Promoção atual sem QAs: dev -> hml direto (tst só manual/preparado)
```

| Esteira | Responsável | Gatilho | Workflow | GitHub Environment | Deploy |
|---|---|---|---|---|---|
| **CI front-end** | Rebeca | PR/push `develop`/`main` com `frontend/**` | [`ci-frontend.yml`](../deploy/github-actions-ci-frontend.yml) | — | Não |
| **CI back-end** | Dohko | PR/push `develop`/`main` com `src/**` etc. | [`ci-backend.yml`](../deploy/github-actions-ci-backend.yml) | — | Não |
| **CI geral** | TL | PR; push `develop`, `main` | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | — | Não (check obrigatório até o admin copiar os CIs separados) |
| **Front dev** | Rebeca | Merge/push na `develop` com `frontend/**`; manual | [`deploy-frontend-development.yml`](../deploy/github-actions-deploy-frontend-development.yml) | `frontend-development` | Automático (com gate ligado) |
| **Front tst** | Rebeca | Manual | [`deploy-frontend-test.yml`](../deploy/github-actions-deploy-frontend-test.yml) | `frontend-test` | Manual (preparado) |
| **Front hml** | Rebeca | Push `release/**`/tag `v*-rc*` com `frontend/**`; manual | [`deploy-frontend-homologation.yml`](../deploy/github-actions-deploy-frontend-homologation.yml) | `frontend-homologation` | Automático (com gate ligado) |
| **Back dev** | Dohko | Merge/push na `develop` com código Python; manual | [`deploy-backend-development.yml`](../deploy/github-actions-deploy-backend-development.yml) | `backend-development` | Automático (com gate ligado) |
| **Back tst** | Dohko | Manual | [`deploy-backend-test.yml`](../deploy/github-actions-deploy-backend-test.yml) | `backend-test` | Manual (preparado) |
| **Back hml** | Dohko | Push `release/**`/tag `v*-rc*` com código Python; manual | [`deploy-backend-homologation.yml`](../deploy/github-actions-deploy-backend-homologation.yml) | `backend-homologation` | Automático (com gate ligado) |
| **Produção blue/green** | Paulo | Merge/push na `main`; tag `vX.Y.Z` (rc não entra); manual com cor | [`deploy-production.yml`](../deploy/github-actions-deploy-production.yml) | `production-blue`/`production-green` (deploy) + `production` (troca, com revisores) | Cor inativa → smoke → aprovação → troca |
| **Rollback produção** | Paulo | Manual, com cor e motivo | [`rollback-production.yml`](../deploy/github-actions-rollback-production.yml) | `production` (com revisores) | Troca de volta à cor anterior |

As esteiras gerais `deploy-development.yml`/`deploy-homologation.yml`
do PR nº 37 foram **substituídas** pelas separadas acima (sem deploy
duplicado). Mudança só de front não implanta back, e vice-versa;
mudança nos dois dispara as duas esteiras do estágio.

Os workflows novos ficam versionados em
`deploy/github-actions-*.yml` (padrão do repositório desde o CI):
a integração usada pelo time **não tem permissão de *workflows***
no GitHub — confirmado em 2026-12-16, erro 403 ao gravar
`.github/workflows/*`. Na ativação, um admin (Sr. Cléo/Paulo) copia
todos os arquivos `deploy/github-actions-*.yml` para `.github/workflows/` (sem o
prefixo `github-actions-`), ou concede a permissão *Workflows* ao
app. Depois de copiados, fonte e cópia ativa devem ficar idênticas
(há teste garantindo isso quando a cópia existe). O CI
(`.github/workflows/ci.yml`) já está ativo e não muda nesta entrega.

## Teste (CI)

O CI geral existente continua valendo para todo PR (Git Flow:
`feature/*` → `develop`, merge só com revisão do TL e CI verde) e,
ao lado dele, os CIs separados rodam só no componente alterado:
**CI front-end** (typecheck + build + testes TypeScript, só
`frontend/**`) e **CI back-end** (pytest + embeds Python + build
Docker/Compose, só código Python). Quando o admin copiar os
workflows novos, a proteção de branch pode passar a exigir os checks
separados; até lá, o CI geral é o check obrigatório:

1. Testes Python do back-end (`pytest`, fakes, sem rede/token real),
   incluindo os testes das próprias esteiras
   (`tests/test_pipelines.py`).
2. Testes do gerador de embeds (JS + Python) e TypeScript do
   front-end (`tsc --noEmit`).
3. Varredura de segredos (`.env` versionado, chave privada, webhook
   e token de bot são barrados).
4. Build da imagem Docker + validação do Compose.
5. SonarQube opcional (sem `SONAR_TOKEN`, pula sem quebrar).
6. Em push na `develop`, artefato zip da baseline.

Nenhum deploy sai da esteira de teste.

## Ambientes no servidor

Modelo para o estágio atual (EC2 único + Caddy, pacote do Paulo):
clones separados por componente/estágio no mesmo servidor; back-end
com `.env` e projeto Compose próprios, front-end estático servido
pelo Caddy (com proxy da API para o back-end do mesmo estágio); o
Caddy é a única porta de entrada.

```text
/opt/sophia/
  backend-development/    painel 127.0.0.1:8101
  backend-homologation/   painel 127.0.0.1:8102
  backend-test/           painel 127.0.0.1:8103
  frontend-development/   estático 127.0.0.1:8114
  frontend-homologation/  estático 127.0.0.1:8112
  frontend-test/          estático 127.0.0.1:8113
  production-blue/        painel 127.0.0.1:8201
  production-green/       painel 127.0.0.1:8202
  production-active-color     (arquivo: blue ou green)
  production-switch.log       (histórico de trocas)
Caddy (443) ──► /etc/caddy/sophia-upstream.caddy ──► cor ativa
```

Regras que valem para todos os ambientes:

- **Isolamento por `guild_id`** continua sendo regra da aplicação;
  ambiente nenhum mistura dado de servidor.
- **Bancos**: back-end dev/tst/hml têm volumes próprios
  (`sophia-backend-*-*`) e nunca tocam
  nos dados de produção. **Blue e green compartilham os mesmos
  volumes** (`sophia-production-mongodb-data`,
  `sophia-production-postgres-data`): a cor nova sobe contra os
  dados reais, sem duplicar banco. Consequência: mudança de esquema
  precisa ser **compatível com a versão anterior** (a cor antiga
  pode voltar no rollback) — migração destrutiva exige GMUD próprio
  e janela combinada.
- **Bot do Discord**: só a **cor ativa** de produção roda o bot.
  A cor inativa sobe só o painel (healthcheck/smoke sem tráfego) e
  o bot dela fica parado — nunca duas Sophias com o mesmo token
  respondendo ao mesmo tempo. Back-end dev/tst/hml também
  sobe só o painel por padrão; bot nesses ambientes só com
  `SOPHIA_START_BOT=1` e **token próprio** (aplicação Discord
  separada), nunca o token de produção.
- **Segredos**: só no `.env` de cada ambiente no servidor
  (`chmod 600`), no Parameter Store (quando a AWS subir) e em
  GitHub Environments. Nunca no repositório, em card ou em chat.
  Os scripts de deploy não leem nem imprimem segredo.
- **Versão registrada**: cada deploy grava `.deployed-version`
  (ambiente, commit, porta, horário UTC) na pasta do ambiente.

Scripts versionados em [`deploy/pipelines/`](../deploy/pipelines/):

| Script | O que faz |
|---|---|
| `deploy-environment.sh <ambiente> <sha>` | Back-end/produção: sobe a stack (Compose + override), para o bot quando não é a cor ativa, smoke e registro de versão. Front-end: valida/publica o estático de `frontend/` e registra a versão (sem bot/banco). Trava por ambiente (`flock`). |
| `switch-production.sh <blue\|green>` | Troca o tráfego: valida a cor nova, para o bot antigo, aponta o Caddy, sobe o bot novo, smoke. Se falhar, restaura a cor anterior. É também o rollback. |
| `smoke-test.sh <url>` | `GET /healthz` com tentativas + `GET /` respondendo 2xx/3xx. |
| `docker-compose.environment.yml` | Override: painel só em `127.0.0.1` na porta do ambiente e volumes nomeados por ambiente (Compose ≥ 2.24). |
| `Caddyfile.example` | Caddy importando o arquivo de upstream que o switch reescreve. |

## Como o deploy chega no servidor (OIDC + SSM)

Sem SSH e sem chave longa da AWS:

1. O workflow assume uma role AWS via **OIDC** do GitHub
   (`aws-actions/configure-aws-credentials`, permissão
   `id-token: write` só no job de deploy; `contents: read` no resto).
2. Envia um comando **SSM Run Command** (`AWS-RunShellScript`) para
   a instância EC2: `git fetch` + `git checkout --detach <sha>` na
   pasta do ambiente e execução do script versionado daquela versão.
3. O workflow acompanha o comando até `Success`/`Failed` e mostra a
   saída (sem segredo) no log da execução.

A role OIDC deve ter permissão mínima: enviar/consultar comando SSM
**só** na instância da Sophia. A trust policy deve restringir ao
repositório `mabgeek/sophia-assistente-mabgeek` e, para produção,
ao GitHub Environment correspondente.

## Produção blue/green em detalhe

1. Merge na `main` (ou tag `vX.Y.Z`, ou disparo manual) inicia a
   esteira. Tag `*-rc*` é recusada aqui — rc é de homologação.
2. A cor de destino é a **inativa**: vem do input manual ou de
   `vars.SOPHIA_PRODUCTION_TARGET_COLOR`. Se a cor de destino for a
   ativa (`vars.SOPHIA_PRODUCTION_ACTIVE_COLOR`) ou não estiver
   definida, a esteira **não implanta nada** e avisa o motivo.
3. Job `deploy-inactive` (Environment `production-blue` ou
   `production-green`): implanta na cor inativa, healthcheck +
   smoke **sem tráfego**, bot da cor nova parado.
4. Job `switch` (Environment **`production`**, com *required
   reviewers*): só roda após aprovação manual e com o smoke verde.
   Troca o upstream do Caddy, para o bot antigo, sobe o bot novo e
   faz smoke local + URL pública (`vars.SOPHIA_PUBLIC_URL`).
5. A cor anterior **continua no ar** com a versão anterior, pronta
   para rollback. Depois da troca, atualizar
   `vars.SOPHIA_PRODUCTION_ACTIVE_COLOR` (e a cor de destino do
   próximo deploy) e registrar no GMUD.

Trava de concorrência: os workflows de produção e rollback usam o
mesmo grupo `sophia-production` com `cancel-in-progress: false` —
nunca dois deploys/trocas de produção ao mesmo tempo. No servidor,
`flock` protege deploy por ambiente e a troca de cor.

### Rollback

- **Rápido (preferido)**: workflow **Rollback produção** → escolher
  a cor anterior + motivo → aprovação no Environment `production` →
  tráfego e bot voltam para a cor anterior, que já está no ar.
- **Manual no servidor** (se o GitHub estiver fora):
  `cd /opt/sophia/production-<cor-anterior> && deploy/pipelines/switch-production.sh <cor-anterior>`.
- Rollback de código sem troca de cor (ex.: as duas cores com a
  versão ruim) é PR de revert aprovado + novo deploy — nunca
  `reset --hard` em produção sem registro no GMUD.
- Banco: como blue/green compartilham os volumes, rollback de cor
  **não** volta dados. É por isso que migração precisa ser
  compatível com a versão anterior (ver acima).

### Caminho de escala

Quando sair do EC2 único, o mesmo desenho vira **ALB com dois target
groups** (blue/green) ou dois serviços ECS, trocando o peso do
listener em vez do upstream do Caddy. Os gates (GMUD, aprovação,
smoke sem tráfego, cor anterior mantida) não mudam. Ver
[escalabilidade](scalability.md).

## Variáveis e segredos por ambiente

Nomes apenas — valores nunca neste documento.

**Variável do repositório (gate geral):**

| Nome | Para quê |
|---|---|
| `SOPHIA_DEPLOY_ENABLED` | `true` liga os deploys; qualquer outro valor mantém tudo desligado com aviso |
| `SOPHIA_PRODUCTION_ACTIVE_COLOR` | Cor ativa atual (`blue`/`green`); atualizar após cada troca |
| `SOPHIA_PRODUCTION_TARGET_COLOR` | Cor inativa do próximo deploy automático de produção |

**Variáveis de cada GitHub Environment**
(`frontend-development`, `frontend-test`, `frontend-homologation`,
`backend-development`, `backend-test`, `backend-homologation`,
`production-blue`, `production-green`, `production`):

| Nome | Para quê |
|---|---|
| `AWS_ROLE_ARN` | Role assumida via OIDC (sem chave longa) |
| `AWS_REGION` | Região do EC2 |
| `SOPHIA_EC2_INSTANCE_ID` | Instância alvo do SSM |
| `SOPHIA_PUBLIC_URL` | URL pública para smoke pós-troca (produção; opcional nos demais) |

**Segredos da aplicação** (token do Discord, Client Secret, sessão,
bancos): `.env` de cada ambiente no servidor e/ou Parameter Store.
Não vão para o GitHub. O único segredo de CI já existente é o
opcional `SONAR_TOKEN` (ver [ci-cd.md](ci-cd.md)).

**Variáveis lidas pelos scripts no servidor** (opcionais, com padrão
seguro): `SOPHIA_DEPLOY_ROOT` (`/opt/sophia`),
`SOPHIA_PANEL_HOST_PORT` (porta do ambiente),
`SOPHIA_MONGODB_VOLUME`, `SOPHIA_POSTGRES_VOLUME`,
`SOPHIA_START_BOT` (só dev/homologação, com token próprio),
`SOPHIA_CADDY_UPSTREAM_FILE`, `SOPHIA_CADDYFILE`,
`SOPHIA_PUBLIC_URL`.

## Ativação (quando a AWS subir)

Ordem combinada — responsáveis entre parênteses:

1. **GMUD aprovado** para a ativação das esteiras/produção
   ([`docs/gmud/gmud-esteiras-sophia.md`](gmud/gmud-esteiras-sophia.md),
   já entregue pelo Paulo; Sr. Cléo, Nones e TL aprovam), **e aprovações
   de Michel (arquiteto de negócios) e do Sr. Cléo (arquiteto de
   soluções) para ir a PRD** (gate do Sr. Cléo, 2026-12-16). Sem isso, parar aqui.
2. Conta AWS pronta: IAM com MFA do Paulo, orçamento/alerta de
   custo, região e tamanho do EC2, Elastic IP (Paulo/Sr. Cléo).
3. Domínio solucionado nesta semana (decisão do Sr. Cléo,
   2026-12-16): `dash.sophia.com.br` validado (registro, DNS,
   pagamento) apontando para o Elastic IP (Sr. Cléo/Nones/Paulo).
   Até lá, homologação no endereço nativo da EC2 após o bootstrap,
   com HTTPS/retorno OAuth limitados sem domínio.
4. Bootstrap do servidor: Docker + Compose ≥ 2.24, Caddy com
   [`Caddyfile.example`](../deploy/pipelines/Caddyfile.example),
   clones em `/opt/sophia/<ambiente>` com `.env` (`chmod 600`) por
   ambiente, agente SSM ativo (Paulo).
5. Role OIDC do repositório com permissão mínima de SSM na
   instância; trust restrita ao repositório/Environments (Paulo).
6. Workflows copiados de `deploy/github-actions-*.yml` para
   `.github/workflows/` por admin (ou permissão *Workflows*
   concedida ao app) e GitHub Environments criados:
   `frontend-development`, `frontend-test`, `frontend-homologation`,
   `backend-development`, `backend-test`, `backend-homologation`,
   `production-blue`, `production-green`, `production` — este
   último (e homologação, se o time quiser) com *required
   reviewers*. Variáveis da tabela acima preenchidas (admin do
   repositório: Sr. Cléo/Paulo).
7. Primeiro deploy manual em **desenvolvimento** com o gate ainda
   desligado? Não: ligar `SOPHIA_DEPLOY_ENABLED=true` só depois dos
   passos 1–6, disparar back/front de desenvolvimento, conferir
   healthcheck, depois homologação (dev -> hml direto, tst manual
   até haver QAs), e só então a primeira troca de produção
   dentro da janela do GMUD, com a VM local ainda de pé como
   retorno até a validação do Sr. Cléo.
8. Registrar a ativação no GMUD (revisão pós-implantação) e no card
   do Trello; atualizar `SOPHIA_PRODUCTION_ACTIVE_COLOR`.

Enquanto isso não acontece, a atualização da VM local continua pelo
timer/systemd descrito em [ci-cd.md](ci-cd.md) — as esteiras novas
não substituem esse caminho até a ativação.

## Decisões (TL, 2026-12-16)

- **Gate desligado por padrão**: pipeline pronta não é ambiente no
  ar. Nenhum workflow finge deploy nem falha por falta de AWS.
- **Blue/green no mesmo EC2** (duas stacks atrás do Caddy) em vez de
  inventar ALB/ECS que ainda não existem; caminho de escala
  documentado acima.
- **Banco compartilhado entre as cores**, isolado nos demais
  ambientes; migração compatível com a versão anterior é regra.
- **Bot só na cor ativa**; dev/homologação sem bot por padrão.
- **OIDC + SSM**, sem SSH e sem chave longa, seguindo o pacote EC2
  do Paulo.
- **Aprovação depois do smoke**: o Environment `production` guarda
  a troca de tráfego, não o deploy na cor inativa.
- **GMUD como gate de processo** para ativar produção, além dos
  gates técnicos.
- **Front/back separados em dev/tst/hml** (Sr. Cléo, 2026-12-16):
  Rebeca responde pelo front, Dohko pelo back, Paulo pela produção
  blue/green; tst preparado/manual e promoção dev -> hml enquanto
  não há QAs.
