# SSO com Discord (OAuth2)

Login da Sophia com a conta do Discord, para o painel web saber quem está
autenticado. Fluxo **authorization code** padrão do OAuth2: o navegador só vê
a tela de autorização do Discord; a troca do `code` por token acontece no
back-end, e a sessão da Sophia é **persistente no servidor** (validade
rolante de 7 dias), com cookie assinado `HttpOnly`.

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
    S->>S: persiste sessão no servidor (tokens criptografados, 7 dias rolantes)
    S-->>U: 302 para / (+ cookie de sessão assinado, HttpOnly)
    U->>S: GET /auth/me (cookie de sessão)
    S-->>U: { "user": { ... }, "session": { ... } }
    Note over S,D: uso válido rola a validade; access vencido renova via refresh token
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
| `DISCORD_REDIRECT_URI` | sim | URI canônica cadastrada em OAuth2 → Redirects |
| `DISCORD_REDIRECT_URIS` | não | URIs alternativas do mesmo ambiente (vírgula/espaço), também cadastradas no Portal |
| `SOPHIA_SESSION_SECRET` | sim | Segredo longo e aleatório que assina a sessão |
| `DISCORD_OAUTH_SCOPES` | não | Padrão: `identify guilds` (painel força os dois) |
| `SOPHIA_SESSION_TTL_SECONDS` | não | Janela rolante da sessão; padrão: 604800 (7 dias) |
| `SOPHIA_COOKIE_SECURE` | não | Sem override: `Secure` só no host HTTPS usado; override explícito vence |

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

- `client_secret`, access token e refresh token nunca vão para o
  navegador nem para logs; no servidor ficam **criptografados** no
  registro da sessão (`panel_sessions`), cuja chave é o hash do
  `session_id`. Trocar `SOPHIA_SESSION_SECRET` invalida cookies e
  registros (logout geral).
- Cookie de sessão: `HttpOnly`, `SameSite=Lax`, `Secure` (fora de
  localhost), assinatura HMAC-SHA256; renovado a cada uso válido,
  rolando a validade por mais 7 dias. Reiniciar o painel não desloga.
- `state` aleatório assinado + cookie próprio protege o callback contra
  CSRF; mutações exigem `X-CSRF-Token` da sessão.
- **Login e callback no mesmo host (obrigatório):** o cookie
  `sophia_oauth_state` é host-only (sem `Domain`). Se o login começa em um
  host (ex.: `https://dev.<ip>.nip.io`) e o `DISCORD_REDIRECT_URI` aponta
  para outro (ex.: gateway ELB `:8082`), o navegador não envia o cookie no
  callback e o login sempre falha com *"State inválido no callback
  (possível CSRF)"* — foi o erro do DEV em 2026-12-17. Correção: cadastrar
  **todos** os hosts do ambiente em OAuth2 → Redirects e listar os
  alternativos em `DISCORD_REDIRECT_URIS`; o back-end escolhe o redirect do
  próprio host da requisição (allowlist, `Host` arbitrário nunca vira
  redirect), usa o mesmo na troca do `code` e marca os cookies `Secure`
  quando o host usado é HTTPS. Host fora da allowlist: o login recomeça no
  host canônico antes de gravar qualquer cookie. Configuração do DEV:
  `DISCORD_REDIRECT_URI=http://sophia-gateway-2059247578.us-east-2.elb.amazonaws.com:8082/auth/discord/callback`
  e `DISCORD_REDIRECT_URIS=https://dev.18.189.147.35.nip.io/auth/discord/callback`
  (ambos cadastrados no Portal), ou promover o nip.io a canônico.
- Expirar/logout apaga só a sessão: configurações e estado/preferências
  do usuário (servidor/módulo/breadcrumb/tema/idioma) permanecem no
  servidor e são restaurados no próximo login. Dado **não salvo** é
  perdido — sem rascunho local recuperável (regra do Dohko).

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
- Sessão persistente no backend configurado (MongoDB/relacional/JSON),
  com refresh automático e revogação por logout/expiração/novo login.
  No fallback JSON, o arquivo precisa estar em disco persistente e ser o
  mesmo entre reinícios/réplicas.


Callback sem `code`, com `error=access_denied` (cancelar) ou erro de OAuth: redirect 302 para `/?auth_error=cancelled|missing_code|login_failed|host_not_configured`, sem JSON cru no navegador; o front avisa de forma amigável e volta ao login.
