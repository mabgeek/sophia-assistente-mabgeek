# Ambientes e URLs — Sophia Bot

Atualizado em 16/12/2026, a pedido do Sr. Cléo.

Este documento é a fonte única das URLs dos ambientes. Nenhuma URL abaixo deve ser considerada ativa enquanto o status não estiver como **no ar** e validado (healthcheck, login/sessão e salvar atrás do Caddy). Não registrar segredos, tokens ou senhas neste arquivo.

| Ambiente | URL | Status em 16/12/2026 | Observações |
|---|---|---|---|
| Desenvolvimento (dev) | Sem URL pública — execução local a partir da branch `develop` | Em uso pelo time | Front (Rebeca) e back (Dohko) em esteiras separadas; baseline atual é a `develop` (PRs #31, #39 e #40 mergeados). |
| Teste (tst) | Sem URL pública | Esteira preparada, promoção pulada por ora | Sem QAs no momento (decisão do Sr. Cléo em 16/12/2026): promoção direta dev → hml. A esteira de tst fica pronta para quando houver QA. |
| Homologação (hml) | Ainda sem URL no ar. Endereço nativo da máquina AWS será publicado aqui assim que o bootstrap validar; URL definitiva planejada: `https://dash-hml.sophia.com.br` | Bootstrap em andamento (Paulo) | Conta/máquina AWS criadas; falta concluir bootstrap (Docker Compose + Caddy), subir a baseline da `develop` e validar sessão/CSRF/RBAC/OAuth2. Domínio `sophia.com.br` em solução esta semana; HTTPS/OAuth2 do Discord ficam limitados até o domínio/DNS. |
| Produção (prod) | URL planejada: `https://dash.sophia.com.br` | Não ativa | Deploy blue/green (Paulo + Dohko), somente com GMUD aprovado (`docs/gmud/gmud-esteiras-sophia.md`), janela definida e domínio/DNS ativos. |

## Regras de atualização

1. Ao subir ou migrar um ambiente, atualizar a URL e o status nesta tabela no mesmo commit/PR da mudança.
2. Só marcar **no ar** depois de validar: healthcheck, login com Discord (SSO), escolha de servidor, salvar no painel atrás do Caddy e um comando do bot.
3. Avisar no canal `#sophia-assistente-mabgeek` a cada mudança de URL/status.
4. Endereço nativo temporário (hml) deve ser substituído pela URL com domínio assim que o DNS estiver ativo, e o redirect OAuth2 do Discord atualizado junto.
