# SSO com Discord (OAuth2)

Login da Sophia com a conta do Discord, para o painel web saber quem está
autenticado. Fluxo **authorization code** padrão do OAuth2: o navegador só vê
a tela de autorização do Discord; a troca do `code` por token acontece no
back-end, e a sessão da Sophia é um cookie assinado `HttpOnly`.

## Fluxo

```mermaid
sequenceDiagram
    participant U as Usuário (navegador)
    participant S as Sophia (back-end)
    participant D as Discord
    U->>S: GET /auth/discord/login
    S-->>U: 302 para discord.com/oauth2/authorize (+ cookie de state)
    U->>D: autoriza (identify + guilds)
    D-->>U: 302 para DISCORD_REDIRECT_URI?code=...&state=...
    U->>S: GET /auth/discord/callback?code=...&state=...
    S->>D: POST /oauth2/token (code + client_secret, só no back-end)
    S->>D: GET /users/@me (Bearer access_token)
    S-->>U: 302 para / (+ cookie de sessão assinado, HttpOnly)
    U->>S: GET /auth/me (cookie de sessão)
    S-->>U: { "user": { ... } }
```

## Configuração no Discord Developer Portal

Quem configura: o dono da aplicação da Sophia (Sr. Cléo) ou quem ele autorizar.

1. Acesse <https://discord.com/developers/applications> e abra a aplicação da Sophia.
2. Em **OAuth2 → General**, copie o **Client ID** e gere/copie o **Client Secret**
   (botão *Reset Secret* gera um novo e invalida o anterior).
3. Em **OAuth2 → Redirects**, adicione a redirect URI exata do ambiente, por exemplo:
   - produção: `https://<dominio-da-sophia>/auth/discord/callback`
   - desenvolvimento local: `http://localhost:8000/auth/discord/callback`
   A URI precisa ser **idêntica** à variável `DISCORD_REDIRECT_URI` (inclusive
   `http` × `https`, porta e caminho), senão o Discord recusa o login.
4. Escopos usados: **`identify`** (id, username, nome de exibição e avatar)
   e **`guilds`** (servidores do usuário e permissões dele em cada um, para
   o painel de administração). Não pedimos `email`.
5. Guarde Client Secret no cofre seguro da equipe; nunca no código, em card
   ou em chat. Se vazar, use *Reset Secret* e atualize o ambiente.

## Variáveis de ambiente (back-end)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `DISCORD_CLIENT_ID` | sim | Client ID da aplicação (OAuth2 → General) |
| `DISCORD_CLIENT_SECRET` | sim | Client Secret; só no back-end |
| `DISCORD_REDIRECT_URI` | sim | URI cadastrada em OAuth2 → Redirects |
| `SOPHIA_SESSION_SECRET` | sim | Segredo longo e aleatório que assina a sessão |
| `DISCORD_OAUTH_SCOPES` | não | Padrão: `identify guilds` (painel força os dois) |
| `SOPHIA_SESSION_TTL_SECONDS` | não | Padrão: 604800 (7 dias) |
| `SOPHIA_COOKIE_SECURE` | não | Padrão: `true`; use `false` só em `http://localhost` |

Exemplo (valores fictícios):

```bash
export DISCORD_CLIENT_ID="000000000000000000"
export DISCORD_CLIENT_SECRET="<do cofre seguro>"
export DISCORD_REDIRECT_URI="http://localhost:8000/auth/discord/callback"
export SOPHIA_SESSION_SECRET="<segredo longo e aleatorio>"
export SOPHIA_COOKIE_SECURE="false"   # apenas desenvolvimento local sem HTTPS
```

## Código

Arquitetura em camadas, como o restante da Sophia:

| Camada | Arquivo | Papel |
|---|---|---|
| Domínio | `src/mabgeek_discord/sso/domain.py` | `DiscordUser`, `Session` |
| Configuração | `src/mabgeek_discord/sso/config.py` | Variáveis de ambiente |
| Adaptador | `src/mabgeek_discord/sso/oauth.py` | Authorize URL, troca de code, `/users/@me` |
| Sessão | `src/mabgeek_discord/sso/session.py` | Cookie assinado (HMAC-SHA256), state anti-CSRF |
| Serviço | `src/mabgeek_discord/sso/service.py` | Orquestra login/callback/sessão |
| Handlers | `src/mabgeek_discord/sso/handlers.py` | Rotas agnósticas de framework |
| Front-end | `frontend/src/index.ts` | Tipos `SsoUser`/`SsoMeResponse`, rotas e formatação |

Rotas sugeridas ao plugar no servidor do painel:
`GET /auth/discord/login`, `GET /auth/discord/callback`, `GET /auth/me`,
`POST /auth/logout`.

## Segurança

- `client_secret` e access token nunca vão para o navegador nem para logs;
  o access token do Discord não é guardado na sessão.
- Cookie de sessão: `HttpOnly`, `SameSite=Lax`, `Secure` (fora de localhost),
  assinatura HMAC-SHA256 e validade configurável.
- `state` aleatório assinado + cookie próprio protege o callback contra CSRF.
- Trocar `SOPHIA_SESSION_SECRET` invalida todas as sessões (logout geral).

## Testes

`tests/test_sso.py` cobre authorize URL (sem segredo), troca de code,
`/users/@me`, rejeição de state forjado, adulteração/expiração de sessão e
os handlers — tudo com transporte falso, sem rede e sem credencial real:

```bash
PYTHONPATH=src python -m pytest tests/test_sso.py -q
```

## Limitações atuais

- O painel de administração já usa este SSO com restrição por servidor:
  só configura quem é dono/administrador/gerenciar servidor onde a Sophia
  está (ver [admin-panel.md](admin-panel.md)).
- Sessão sem banco de dados (cookie assinado + estado em memória no painel);
  revogação individual e refresh token ficam para quando houver persistência.
