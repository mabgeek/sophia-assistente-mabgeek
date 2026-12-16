# Pipelines e ambientes (dev, teste, homologação, produção blue/green)

Guia completo: [Pipelines e ambientes](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/pipelines.md).

## As esteiras

| Esteira | Gatilho | O que faz |
|---|---|---|
| **Teste** | PR e push `develop`/`main` | CI completo (testes Python/TS, embeds, varredura de segredos, build Docker, Sonar opcional), sem deploy |
| **Desenvolvimento** | Merge na `develop` | Deploy automático no ambiente `development` |
| **Homologação** | Branch `release/**`, tag `v*-rc*` ou manual | Deploy em `homologation` para validação do Sr. Cléo/Michel antes de produção |
| **Produção blue/green** | Merge na `main`, tag `vX.Y.Z` ou manual | Deploy na cor **inativa** (blue ou green), healthcheck + smoke sem tráfego, aprovação no Environment `production` e só então troca de tráfego no Caddy |
| **Rollback** | Manual, com cor e motivo | Volta tráfego e bot para a cor anterior, que continua no ar |

## Regras de ouro

- **Gate desligado por padrão**: sem `SOPHIA_DEPLOY_ENABLED=true` e
  GitHub Environments configurados, nenhum workflow altera ambiente
  nenhum — eles avisam e terminam verdes. A AWS ainda não está no
  ar; a Sophia segue na VM local até a ativação.
- **GMUD aprovado é pré-requisito para ativar produção.** Artefato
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

- Desenvolvimento: `127.0.0.1:8101`
- Homologação: `127.0.0.1:8102`
- Produção blue: `127.0.0.1:8201`
- Produção green: `127.0.0.1:8202`

Scripts em `deploy/pipelines/` (`deploy-environment.sh`,
`switch-production.sh`, `smoke-test.sh`); workflows versionados em
`deploy/github-actions-*.yml` — um admin copia para
`.github/workflows/` na ativação (a integração do time não tem
permissão de workflows no GitHub).
