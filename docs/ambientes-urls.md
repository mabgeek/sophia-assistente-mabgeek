# Ambientes e URLs — Sophia Bot

Atualizado em 16/12/2026, a pedido do Sr. Cléo.

Este documento é a fonte única das URLs dos ambientes. Nenhuma URL abaixo deve ser considerada ativa enquanto o status não estiver como **no ar** e validado (healthcheck, login/sessão e salvar atrás do Caddy). Não registrar segredos, tokens ou senhas neste arquivo.

| Ambiente | URL | Status em 16/12/2026 | Observações |
|---|---|---|---|
| Desenvolvimento (dev) | Sem URL pública — execução local a partir da branch `develop` | Em uso pelo time | Front (Rebeca) e back (Dohko) em esteiras separadas (PR #41); baseline atual é a `develop` (PRs #31, #39, #40 e #41 mergeados). |
| Teste (tst) | Ainda sem URL no ar. Endereço nativo público será publicado aqui assim que o bootstrap validar; URL definitiva planejada: `https://dash-tst.sophia.com.br` | URL pública requerida pelo Sr. Cléo para os QAs atuarem | Esteira tst separada front/back preparada com disparo manual (PR #41). Falta concluir o bootstrap, subir tst isolado de hml (portas próprias front/back), publicar o endereço nativo temporário e validar healthcheck/login/salvar. Promoção dev → hml direto segue até tst estar no ar e os QAs atuarem. |
| Homologação (hml) | Ainda sem URL no ar. Endereço nativo da máquina AWS será publicado aqui assim que o bootstrap validar; URL definitiva planejada: `https://dash-hml.sophia.com.br` | Bootstrap em andamento (Paulo) | Conta/máquina AWS criadas; falta concluir bootstrap (Docker Compose + Caddy), subir a baseline da `develop` e validar sessão/CSRF/RBAC/OAuth2. Domínio `sophia.com.br` em solução esta semana; HTTPS/OAuth2 do Discord ficam limitados até o domínio/DNS. |
| Produção (prd-blue / prd-green) | URL planejada: `https://dash.sophia.com.br` | Não ativa | Nomenclatura ratificada pelo Sr. Cléo em 16/12/2026: dev/tst/hml/prd-blue/prd-green. Deploy blue/green (Paulo + Dohko), somente com GMUD aprovado (`docs/gmud/gmud-esteiras-sophia.md`), janela definida e domínio/DNS ativos. |

## Regras de atualização

1. Ao subir ou migrar um ambiente, atualizar a URL e o status nesta tabela no mesmo commit/PR da mudança.
2. Só marcar **no ar** depois de validar: healthcheck, login com Discord (SSO), escolha de servidor, salvar no painel atrás do Caddy e um comando do bot.
3. Avisar no canal `#sophia-assistente-mabgeek` a cada mudança de URL/status.
4. Endereço nativo temporário (tst/hml) deve ser substituído pela URL com domínio assim que o DNS estiver ativo, e o redirect OAuth2 do Discord atualizado junto.
