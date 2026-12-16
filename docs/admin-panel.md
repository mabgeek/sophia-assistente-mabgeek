# Painel de administração da Sophia

Site para administrar a Sophia por servidor: o usuário entra com a conta do
Discord (SSO), vê os servidores onde ele é dono ou tem permissão de
**Administrador**/**Gerenciar servidor**, e configura a Sophia onde ela já
está presente — prefixo, mensagem ao mencionar, ligar/desligar recursos,
botões de cargo e painéis de cargos por reação. Servidores sem a Sophia mostram o botão para adicioná-la
(link de convite, ver [multi-server.md](multi-server.md)).

Servidor web em **Python somente com a biblioteca padrão**
(`http.server`), front-end simples em HTML/CSS/JS sem build
(`src/mabgeek_discord/panel/static/`), tipos espelhados no TypeScript
(`frontend/src/index.ts`). Roda leve na mesma VM do bot, como processo
separado, compartilhando os mesmos arquivos JSON de configuração
(`guild_configs.json`, `button_roles.json` e `reaction_roles.json`) — os
repositories recarregam o
arquivo a cada leitura, então o que o painel salva vale para o bot online
sem reiniciar.

## Fluxo de login (SSO com Discord)

```mermaid
sequenceDiagram
    participant U as Usuário (navegador)
    participant P as Painel (back-end)
    participant D as Discord
    U->>P: GET /auth/discord/login
    P-->>U: 302 para discord.com/oauth2/authorize (identify + guilds)
    U->>D: login e autorização na tela oficial do Discord
    D-->>U: 302 para DISCORD_REDIRECT_URI?code=...&state=...
    U->>P: GET /auth/discord/callback?code=...&state=...
    P->>D: POST /oauth2/token (code + client_secret, só no back-end)
    P->>D: GET /users/@me (quem é o usuário)
    P-->>U: 302 para / (+ cookie de sessão assinado, HttpOnly)
    U->>P: GET /api/guilds (cookie)
    P->>D: GET /users/@me/guilds (Bearer, escopo guilds)
    P->>D: GET /users/@me/guilds (Bot, somente leitura)
    P-->>U: servidores administráveis × Sophia presente
```

A Sophia **nunca pede usuário e senha**: a tela de login é do Discord.
Escopos pedidos: `identify` (id, nome, avatar) e `guilds` (servidores do
usuário e permissões dele em cada um). Não pedimos `email`.

## Configuração no Discord Developer Portal

Quem configura: o dono da aplicação da Sophia (Sr. Cléo) ou quem ele autorizar.

1. Acesse <https://discord.com/developers/applications> e abra a aplicação Sophia.
2. Em **OAuth2 → General**, copie o **Client ID** e o **Client Secret**
   (*Reset Secret* gera um novo e invalida o anterior).
3. Em **OAuth2 → Redirects**, adicione a redirect URI exata do painel:
   - produção: `https://<dominio-do-painel>/auth/discord/callback`
   - desenvolvimento local: `http://localhost:8000/auth/discord/callback`
   Precisa ser **idêntica** à variável `DISCORD_REDIRECT_URI` (http × https,
   porta e caminho), senão o Discord recusa o login.
4. Em **Bot**, ligue **Public Bot** para qualquer servidor poder adicionar a
   Sophia pelo link de convite do painel.
5. Guarde Client Secret e token do bot no cofre seguro; nunca em código,
   card ou chat. Vazou? Rotacione e atualize o ambiente.

## Variáveis de ambiente (back-end)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `DISCORD_CLIENT_ID` | sim | Client ID da aplicação (OAuth2 → General) |
| `DISCORD_CLIENT_SECRET` | sim | Client Secret; só no back-end |
| `DISCORD_REDIRECT_URI` | sim | URI cadastrada em OAuth2 → Redirects |
| `SOPHIA_SESSION_SECRET` | sim | Segredo longo e aleatório que assina a sessão |
| `DISCORD_BOT_TOKEN` | sim | Token do bot; só no back-end (servidores/canais/cargos, publicar painéis de reação) |
| `SOPHIA_PANEL_HOST` | não | Padrão `127.0.0.1` (atrás de proxy reverso) |
| `SOPHIA_PANEL_PORT` | não | Padrão `8000` |
| `SOPHIA_GUILD_CONFIGS_FILE` | não | Mesmo JSON do bot (padrão `guild_configs.json`) |
| `SOPHIA_BUTTON_ROLES_FILE` | não | Mesmo JSON do bot (padrão `button_roles.json`) |
| `SOPHIA_REACTION_ROLES_FILE` | não | Mesmo JSON do bot (padrão `reaction_roles.json`) |
| `SOPHIA_BOT_PRESENCE` | não | Presença global exibida no painel (somente leitura) |
| `SOPHIA_COOKIE_SECURE` | não | Padrão `true`; `false` só em `http://localhost` |
| `SOPHIA_SESSION_TTL_SECONDS` | não | Janela rolante da sessão; padrão 604800 (7 dias) |
| `SOPHIA_REGISTRY_FILE` | não | JSON de cadastros/sessões/estado no fallback local (padrão `registry.json`) |

## Como rodar

Na VM (mesma pasta do bot, para compartilhar os JSON de configuração):

```bash
cd ~/sophia-assistente-mabgeek
git pull
# variáveis acima exportadas no ambiente (ou via systemd, abaixo)
PYTHONPATH=src python3 -m mabgeek_discord panel --check   # valida sem subir
PYTHONPATH=src python3 -m mabgeek_discord panel           # sobe o painel
```

Abra `http://localhost:8000` (local) ou o domínio configurado. Para
desenvolvimento local sem HTTPS, use também `SOPHIA_COOKIE_SECURE=false` e a
redirect URI `http://localhost:8000/auth/discord/callback` cadastrada no
portal.

Em produção, rode atrás de um **proxy reverso com HTTPS** (Caddy/Nginx) e
mantenha `SOPHIA_PANEL_HOST=127.0.0.1`: o cookie de sessão é `Secure` e o
Discord exige HTTPS fora de localhost.

### systemd (exemplo)

`deploy/sophia-panel.service` segue o mesmo padrão do bot: segredos somente
em `/etc/sophia/sophia.env` (`chmod 600`), nunca no repositório.

```bash
sudo cp deploy/sophia-panel.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sophia-panel
sudo systemctl status sophia-panel
```

## O que dá para configurar por servidor

| Campo | Efeito |
|---|---|
| Prefixo | Prefixo dos comandos naquele servidor (`!ping`, `?ping`...) |
| Mensagem ao mencionar | Resposta personalizada ao mencionar a Sophia (vazio = ajuda padrão) |
| Comandos ligados/desligados | `!ping`/`!status`/`!help` naquele servidor |
| Responder menções | Liga/desliga a resposta ao mencionar a Sophia |
| Botões de cargo ligados/desligados | Toggle de cargos pelos botões |
| Cargos por reação ligados/desligados | Liga/desliga os painéis de reação do servidor |
| Boas-vindas | Preferência salva; envio automático ainda em preparação |
| Botões de cargo | Lista `slug → ID do cargo` (`sophia:role:<slug>` no gerador de embeds) |
| Cargos por reação | Painéis emoji → cargo estilo Carl-bot (canal, modo, publicar); ver [reaction-roles.md](reaction-roles.md) |

A **presença** ("Jogando MabGeek | !help") é global do bot no Discord — uma
só para todos os servidores — definida por `SOPHIA_BOT_PRESENCE` no processo
do bot; o painel apenas exibe.

Botões antigos sem servidor associado (criados antes do painel) aparecem em
todos os servidores e são adotados pelo servidor que os salvar; um slug já
usado em outro servidor não pode ser reutilizado (o `custom_id` é único).

## Segurança

- **Autorização por servidor**: listar/editar exige ser dono ou ter
  Administrador/Gerenciar servidor naquele servidor (dados frescos do
  Discord a cada requisição, cache de 30s) **e** a Sophia estar presente.
  Sem isso: `403`.
- **Segredos só no back-end**: Client Secret e token do bot nunca vão para
  o navegador/logs/disco. Access/refresh token do usuário ficam
  criptografados no registro da sessão no servidor, nunca em texto puro.
- **Sessão persistente e rolante**: cookie assinado (HMAC-SHA256),
  `HttpOnly`, `SameSite=Lax`, `Secure` fora de localhost. O estado
  autoritativo fica no servidor (`panel_sessions`); cada uso válido rola a
  validade por mais 7 dias e renova o cookie; reiniciar o painel não
  desloga. Estado/preferências do usuário (`panel_states`: servidor,
  módulo, breadcrumb, tema, idioma) são restaurados ao voltar.
- **Não salvo é perdido**: só persiste o salvo explicitamente via API.
  Perder a sessão descarta alterações não salvas — sem rascunho local
  recuperável.
- **CSRF**: `state` assinado no login e token CSRF por sessão exigido em
  toda mutação (`POST`/`PUT`/`DELETE`), além do `SameSite=Lax`.
- **Cabeçalhos**: CSP restritiva, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer`, anti-iframe. Corpo JSON limitado a 64 KB.
- Erros da API do Discord viram `502` genérico, sem vazar corpo/credenciais.

## API JSON

| Rota | Descrição |
|---|---|
| `GET /api/me` | Usuário logado, token CSRF, sessão e link de convite |
| `GET /api/frontend/bootstrap` | Guilds, módulos, breadcrumb, estado/preferências |
| `GET|PUT /api/frontend/state` | Estado do usuário (PUT com CSRF) |
| `GET /api/guilds` | Servidores administráveis × Sophia presente + convite |
| `GET /api/guilds/<id>` | Config, botões de cargo, painéis de reação e presença global |
| `PUT /api/guilds/<id>/config` | Edita config (admin do servidor + CSRF) |
| `PUT /api/guilds/<id>/button-roles` | Substitui botões do servidor (admin + CSRF) |
| `GET /api/guilds/<id>/channels` · `.../roles` | Canais/cargos para os seletores (admin) |
| `GET|POST /api/guilds/<id>/reaction-roles` | Lista/cria painéis de cargos por reação |
| `PUT|DELETE /api/guilds/<id>/reaction-roles/<panel>` | Edita/exclui painel (admin + CSRF) |
| `POST /api/guilds/<id>/reaction-roles/<panel>/publish` | Publica no Discord e adiciona as reações |
| `POST /auth/logout` | Encerra a sessão (CSRF) |
| `GET /healthz` | Saúde do processo |

## Testes

`tests/test_panel.py` cobre login completo, cruzamento
administrador × presença, `403` para não-admin/sem Sophia, CSRF, edição
persistindo no JSON compartilhado com o bot, botões de cargo (conflito entre
servidores, validações), logout/reinício de sessão, CLI `--check` e smoke
test do servidor HTTP — tudo com transporte falso, sem rede nem segredo real:

```bash
PYTHONPATH=src python -m pytest tests/test_panel.py -q
```

## Limitações atuais

- Sessão/estado persistidos no backend compartilhado; no fallback JSON,
  réplicas precisam do mesmo arquivo em disco persistente (produção:
  MongoDB/relacional/hybrid).
- Configurações no backend de persistência compartilhado com o bot
  (JSON local por padrão; MongoDB/relacional/hybrid por variáveis de
  ambiente — [database.md](database.md)). Bot e painel precisam do mesmo
  backend.
- Boas-vindas/despedida: seção própria na tela do servidor (canal de cada
  embed, textos, cor, imagem, toggles) — [member-events.md](member-events.md).
  Requer a Server Members Intent ligada no Developer Portal.
- Editor visual de embeds (fase 4) e slash commands ainda não entram aqui.
