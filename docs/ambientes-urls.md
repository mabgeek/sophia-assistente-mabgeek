# Ambientes e URLs — Sophia

Atualizado em 2026-12-16, a pedido do Sr. Cléo (Slack, 13:46).

Este documento é a **fonte única das URLs dos ambientes** da Sophia.
Nenhuma URL abaixo deve ser considerada ativa enquanto o status não
estiver como **no ar** e validado (healthcheck, login/sessão e salvar
atrás do Caddy). URL que ainda não existe entra marcada **a publicar** —
nunca inventar endereço. Não registrar segredos, tokens ou senhas
neste arquivo.

Esteiras e gates: [pipelines.md](pipelines.md). Pipelines de
dev/tst/hml são **separadas front-end x back-end** (PR nº 41):
front-end com a **Rebeca**, back-end com o **Dohko**; produção
blue/green geral com o **Paulo**. Nomenclatura ratificada pelo
Sr. Cléo em 2026-12-16: dev/tst/hml/prd-blue/prd-green (também responsável pelo bootstrap
da EC2 e por publicar a URL nativa de homologação).

## Tabela de ambientes

| Ambiente | Componente | Responsável | URL | Status em 2026-12-16 | Observações |
|---|---|---|---|---|---|
| Desenvolvimento (dev) | Front-end | Rebeca | Sem URL pública — execução local a partir da `develop` | Em uso pelo time | Esteira `frontend-development`; baseline é a `develop`. |
| Desenvolvimento (dev) | Back-end | Dohko | Sem URL pública — execução local a partir da `develop` | Em uso pelo time | Esteira `backend-development`; bot local só com token próprio. |
| Teste (tst) | Front-end | Rebeca (bootstrap: Paulo) | **A publicar** — URL pública requerida pelo Sr. Cléo para os QAs; endereço nativo a publicar após o bootstrap; definitiva planejada: `https://dash-tst.sophia.com.br` | Ainda sem URL no ar | Esteira tst separada preparada, disparo manual (PR nº 41); falta bootstrap e subir tst isolado de hml. Promoção dev -> hml direto segue até tst estar no ar. |
| Teste (tst) | Back-end | Dohko (bootstrap: Paulo) | **A publicar** — mesma URL pública de tst acima | Ainda sem URL no ar | Portas próprias front/back, isolado de hml; validar healthcheck/login/salvar antes de marcar no ar. |
| Homologação (hml) | Front-end | Rebeca | **A publicar** — URL nativa da EC2 a ser preenchida pelo Paulo após o bootstrap; definitiva planejada: `https://dash-hml.sophia.com.br` | Bootstrap em andamento (Paulo) | Front estático atrás do Caddy, proxy da API para o back-end hml. |
| Homologação (hml) | Back-end | Dohko (bootstrap: Paulo) | **A publicar** — URL nativa da EC2 a ser preenchida pelo Paulo após o bootstrap; definitiva planejada: `https://dash-hml.sophia.com.br` | Bootstrap em andamento (Paulo) | EC2 criada; falta concluir bootstrap Docker Compose + Caddy, subir a `develop` atual e validar sessão/CSRF/RBAC/OAuth2. Domínio `sophia.com.br` a solucionar esta semana; HTTPS e retorno OAuth2 do Discord limitados até o domínio/DNS. |
| Produção (prd-blue) | Aplicação inteira | Paulo | **A publicar** — cor inativa, sem URL pública própria; definitiva planejada: `https://dash.sophia.com.br` (aponta para a cor ativa) | Desligada | Só ativa com GMUD aprovado e aprovações de Michel (negócios) e Sr. Cléo (soluções); smoke sem tráfego antes da troca. |
| Produção (prd-green) | Aplicação inteira | Paulo | **A publicar** — cor inativa, sem URL pública própria; definitiva planejada: `https://dash.sophia.com.br` (aponta para a cor ativa) | Desligada | Idem: blue/green com rollback para a cor anterior. |
| Produção (ativa) | Aplicação inteira | Paulo | Planejada: `https://dash.sophia.com.br` | Não ativa | Deploy desligado pelo gate `SOPHIA_DEPLOY_ENABLED` até GMUD aprovado, aprovações de Michel (arquiteto de negócios) e Sr. Cléo (arquiteto de soluções) para ir a PRD, domínio/DNS e janela definidos. Ver [gmud/gmud-esteiras-sophia.md](gmud/gmud-esteiras-sophia.md). |

## Campos a preencher (Paulo)

Ao concluir o bootstrap, o Paulo preenche aqui — no mesmo PR/commit
que subir o ambiente — e avisa no canal `#sophia-assistente-mabgeek`:

- URL pública/nativa de teste (tst, para os QAs): **a publicar**
- URL nativa de homologação (front + back): **a publicar**
- Data/hora da validação (healthcheck, SSO, salvar atrás do Caddy,
  comando do bot): **a publicar**
- Commit/versão implantada em hml: **a publicar**

## Pendências (Paulo)

- Bootstrap de tst + hml na EC2 (Docker Compose + Caddy) e subida da
  baseline da `develop`, publicando as URLs nativas acima.
- Copiar os workflows `deploy/github-actions-*.yml` para
  `.github/workflows/` (admin) e criar os GitHub Environments
  separados front/back.
- GMUD aprovado antes de qualquer produção.
- **Gate de produção (decisão do Sr. Cléo, 2026-12-16): ir para produção (PRD) exige aprovação de Michel Piroutek (arquiteto de negócios) e do Sr. Cléo (arquiteto de soluções), além do GMUD aprovado.** Sem essas aprovações registradas, não se ativa produção, não se liga o gate de deploy e não se troca tráfego blue/green.

## Regras de atualização

1. Ao subir ou migrar um ambiente, atualizar URL e status nesta
   tabela no mesmo commit/PR da mudança.
2. Só marcar **no ar** depois de validar: healthcheck, login com
   Discord (SSO), escolha de servidor, salvar no painel atrás do
   Caddy e um comando do bot.
3. Avisar no canal `#sophia-assistente-mabgeek` a cada mudança de
   URL/status.
4. Endereço nativo temporário (hml) deve ser substituído pela URL
   com domínio assim que o DNS estiver ativo, e o redirect OAuth2
   do Discord atualizado junto.
5. Produção só muda de status com GMUD aprovado e aprovações de Michel (negócios) e Sr. Cléo (soluções) registradas; registrar a cor
   ativa (blue/green) aqui a cada troca.

## DEV nip.io × gateway ELB — SSO no mesmo host (2026-12-17)

O DEV passou a responder também em `https://dev.18.189.147.35.nip.io/`
(Caddy redireciona o `http://` para HTTPS), mas o
`DISCORD_REDIRECT_URI` continuava apontando para
`http://sophia-gateway-2059247578.us-east-2.elb.amazonaws.com:8082/auth/discord/callback`.
Como o cookie `sophia_oauth_state` é host-only, o login iniciado no
nip.io falhava no callback do ELB com *"State inválido no callback
(possível CSRF)"* (print da Rebeca, 2026-12-17 14:39).

Correção (código + configuração, dono Paulo/Dohko):

1. Cadastrar no Discord Developer Portal (OAuth2 → Redirects):
   `https://dev.18.189.147.35.nip.io/auth/discord/callback` (manter o do
   ELB enquanto ele for usado).
2. No ambiente DEV: `DISCORD_REDIRECT_URIS=https://dev.18.189.147.35.nip.io/auth/discord/callback`
   (ou promover o nip.io a `DISCORD_REDIRECT_URI` canônico).
3. Redeploy do back-end DEV e validar a jornada inteira no nip.io:
   Entrar com Discord → autorizar → sessão → Escolha um servidor → Painel.
   Sem o passo 1–2, o login iniciado no nip.io recomeça no host canônico
   (ELB) em vez de falhar no callback.
