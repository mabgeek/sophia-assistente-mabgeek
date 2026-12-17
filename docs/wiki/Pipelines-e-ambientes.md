# Pipelines e ambientes (front/back separados em dev/tst/hml, produção blue/green)

Guia completo: [Pipelines e ambientes](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/pipelines.md).

## As esteiras

Decisão do Sr. Cléo (2026-12-16): **front-end (Rebeca)** e
**back-end (Dohko)** têm pipelines separadas em dev/tst/hml;
**produção blue/green** segue geral, com o Paulo. Sem QAs ainda, a
promoção é **dev -> hml direto** e o tst fica preparado (manual).

| Esteira | Gatilho | O que faz |
|---|---|---|
| **CI front-end** | PR/push com `frontend/**` | Typecheck + build + testes TypeScript, sem deploy |
| **CI back-end** | PR/push com `src/**` etc. | Pytest + embeds Python + build Docker/Compose, sem deploy |
| **CI geral** | PR e push `develop`/`main` | CI completo atual (check obrigatório até o admin copiar os separados), sem deploy |
| **Front dev/tst/hml** | `develop`/`release/**`/rc com `frontend/**`; tst manual | Deploy em `frontend-development`/`frontend-test`/`frontend-homologation` |
| **Back dev/tst/hml** | `develop`/`release/**`/rc com código Python; tst manual | Deploy em `backend-development`/`backend-test`/`backend-homologation` |
| **Produção blue/green** | Merge na `main`, tag `vX.Y.Z` ou manual | Deploy na cor **inativa** (blue ou green), healthcheck + smoke sem tráfego, aprovação no Environment `production` e só então troca de tráfego no Caddy |
| **Rollback** | Manual, com cor e motivo | Volta tráfego e bot para a cor anterior, que continua no ar |

## Regras de ouro

- **Gate desligado por padrão**: sem `SOPHIA_DEPLOY_ENABLED=true` e
  GitHub Environments configurados, nenhum workflow altera ambiente
  nenhum — eles avisam e terminam verdes. A AWS ainda não está no
  ar; a Sophia segue na VM local até a ativação.
- **GMUD aprovado é pré-requisito para ativar produção**, junto das aprovações de Michel (arquiteto de negócios) e do Sr. Cléo (arquiteto de soluções) para ir a PRD (gate do Sr. Cléo, 2026-12-16). Artefato
  criado pelo Paulo e versionado em
  [`docs/gmud/gmud-esteiras-sophia.md`](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/gmud/gmud-esteiras-sophia.md)
  (commit `e6988c3`), com riscos, janela, plano, validações,
  rollback, aprovações, comunicação e revisão pós-implantação.
  **Status: aguardando aprovação de Sr. Cléo, Nones e TL.**
- **Bot só na cor ativa**: a cor inativa sobe só o painel, sem
  tráfego. Nunca duas Sophias com o mesmo token.
- **Banco compartilhado entre blue e green**; desenvolvimento e
  homologação têm bancos próprios e nunca tocam produção. Migração
  precisa ser compatível com a versão anterior (rollback de cor não
  volta dados).
- **OIDC + SSM**, sem SSH e sem chave longa da AWS. Segredos só no
  `.env` do servidor/Parameter Store/GitHub Environments.
- **Nunca dois deploys de produção ao mesmo tempo** (trava de
  concorrência no GitHub + `flock` no servidor).

## Portas locais (atrás do Caddy)

- Back-end dev/hml/tst: `127.0.0.1:8101` / `8102` / `8103`
- Front-end dev/hml/tst: `127.0.0.1:8114` / `8112` / `8113`
- Produção blue: `127.0.0.1:8201`
- Produção green: `127.0.0.1:8202`

Scripts em `deploy/pipelines/` (`deploy-environment.sh`,
`switch-production.sh`, `smoke-test.sh`); workflows versionados em
`deploy/github-actions-*.yml` — um admin copia para
`.github/workflows/` na ativação (a integração do time não tem
permissão de workflows no GitHub).
