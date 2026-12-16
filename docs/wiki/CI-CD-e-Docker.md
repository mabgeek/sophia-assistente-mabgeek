# CI/CD e Docker

## CI/CD

Guia completo: [CI/CD](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/ci-cd.md).

- **CI (GitHub Actions):** testes Python, testes do gerador de embeds,
  `tsc --noEmit`, varredura de segredos, artefato baseline em push na
  `develop` e job opcional de **SonarQube/SonarCloud** (token só via
  secret `SONAR_TOKEN`; sem secret, o job avisa e pula).
- O CI já roda sozinho a cada PR/merge (`.github/workflows/ci.yml`);
  cópias dos workflows também ficam em `deploy/github-actions-*.yml`
  para o caso de a integração do time não ter permissão de workflows.
- **Esteiras por ambiente** (desenvolvimento, teste, homologação e
  produção blue/green): ver [Pipelines e ambientes](Pipelines-e-ambientes.md).
  Deploy real nasce desligado (gate `SOPHIA_DEPLOY_ENABLED`) até a
  AWS subir e o GMUD ser aprovado.
- **CD (atualização da VM):** modelo *pull*, sem segredos no GitHub —
  timer systemd a cada 5 minutos roda `deploy/update.sh`
  (pull fast-forward da `develop`, instala, reinicia bot/painel,
  checa `/healthz`, rollback se falhar). Webhook foi descartado porque
  a VM está atrás de NAT.

## Docker

Guia completo: [Docker](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/docker.md).

- `docker compose up -d --build` sobe **bot + painel + MongoDB +
  PostgreSQL** (volumes, healthchecks, `restart: unless-stopped`),
  sem terminais abertos e voltando sozinho após reinício da VM.
- Antes de subir na VM, pare bot/painel dos terminais para não duplicar
  a Sophia nem ocupar a porta 8000.
- `.env` a partir do `.env.example`, trocando as senhas placeholder de
  forma consistente com as URIs. Segredo nenhum no Git.
- Produção ainda pede HTTPS/reverse proxy e redirect OAuth2 final.
