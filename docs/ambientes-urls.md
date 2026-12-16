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
blue/green geral com o **Paulo** (também responsável pelo bootstrap
da EC2 e por publicar a URL nativa de homologação).

## Tabela de ambientes

| Ambiente | Componente | Responsável | URL | Status em 2026-12-16 | Observações |
|---|---|---|---|---|---|
| Desenvolvimento (dev) | Front-end | Rebeca | Sem URL pública — execução local a partir da `develop` | Em uso pelo time | Esteira `frontend-development`; baseline é a `develop`. |
| Desenvolvimento (dev) | Back-end | Dohko | Sem URL pública — execução local a partir da `develop` | Em uso pelo time | Esteira `backend-development`; bot local só com token próprio. |
| Teste (tst) | Front-end | Rebeca | **A publicar** (sem URL pública) | Esteira preparada, disparo manual | Sem QAs no momento (decisão do Sr. Cléo, 2026-12-16): promoção dev -> hml direto. |
| Teste (tst) | Back-end | Dohko | **A publicar** (sem URL pública) | Esteira preparada, disparo manual | Idem: tst pronto para quando houver QA. |
| Homologação (hml) | Front-end | Rebeca | **A publicar** — URL nativa da EC2 a ser preenchida pelo Paulo após o bootstrap; definitiva planejada: `https://dash-hml.sophia.com.br` | Bootstrap em andamento (Paulo) | Front estático atrás do Caddy, proxy da API para o back-end hml. |
| Homologação (hml) | Back-end | Dohko (bootstrap: Paulo) | **A publicar** — URL nativa da EC2 a ser preenchida pelo Paulo após o bootstrap; definitiva planejada: `https://dash-hml.sophia.com.br` | Bootstrap em andamento (Paulo) | EC2 criada; falta concluir bootstrap Docker Compose + Caddy, subir a `develop` atual e validar sessão/CSRF/RBAC/OAuth2. Domínio `sophia.com.br` a solucionar esta semana; HTTPS e retorno OAuth2 do Discord limitados até o domínio/DNS. |
| Produção blue | Aplicação inteira | Paulo | **A publicar** — cor inativa, sem URL pública própria; definitiva planejada: `https://dash.sophia.com.br` (aponta para a cor ativa) | Desligada | Só ativa com GMUD aprovado; smoke sem tráfego antes da troca. |
| Produção green | Aplicação inteira | Paulo | **A publicar** — cor inativa, sem URL pública própria; definitiva planejada: `https://dash.sophia.com.br` (aponta para a cor ativa) | Desligada | Idem: blue/green com rollback para a cor anterior. |
| Produção (ativa) | Aplicação inteira | Paulo | Planejada: `https://dash.sophia.com.br` | Não ativa | Deploy desligado pelo gate `SOPHIA_DEPLOY_ENABLED` até GMUD aprovado (Sr. Cléo, Nones e TL), domínio/DNS e janela definidos. Ver [gmud/gmud-esteiras-sophia.md](gmud/gmud-esteiras-sophia.md). |

## Campos a preencher (Paulo)

Ao concluir o bootstrap, o Paulo preenche aqui — no mesmo PR/commit
que subir o ambiente — e avisa no canal `#sophia-assistente-mabgeek`:

- URL nativa de homologação (front + back): **a publicar**
- Data/hora da validação (healthcheck, SSO, salvar atrás do Caddy,
  comando do bot): **a publicar**
- Commit/versão implantada em hml: **a publicar**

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
5. Produção só muda de status com GMUD aprovado; registrar a cor
   ativa (blue/green) aqui a cada troca.
