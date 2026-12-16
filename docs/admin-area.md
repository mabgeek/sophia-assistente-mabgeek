# Área de administração do time (visão privada do painel)

O painel da Sophia tem **duas visões**:

1. **Pública (usuários)** — a de sempre: cada pessoa entra com o Discord e
   configura a Sophia nos servidores onde é dona/administradora
   ([admin-panel.md](admin-panel.md)).
2. **Privada (time MabGeek)** — dashboard de status dos serviços e da
   aplicação, visão geral de servidores/configurações e **registro de
   eventos (auditoria) de tudo** que acontece no painel.

## Quem acessa — credenciais individuais, sem senha compartilhada

Cada membro do time tem **usuário e senha próprios** da administração
(login individual na tela 🔒 Administração do time) — **não existe senha
compartilhada**. Alternativamente, quem está em `SOPHIA_ADMIN_USER_IDS`
também entra pelo SSO Discord com a própria conta (perfil `admin`).
Cada evento da auditoria identifica **quem** acessou e fez cada ação
(`actor_id` + `actor_name`).

### Senhas: só hash forte, nunca texto puro

- Hash **PBKDF2-HMAC-SHA256** (stdlib), 600 mil iterações, **salt
  aleatório por usuário**, verificação em tempo constante; senha mínima
  de 12 caracteres. Nem no banco/arquivo, nem em log, nem na API aparece
  senha ou hash.
- Sessão admin (usuário/senha do time): cookie assinado
  `HttpOnly`/`SameSite=Lax` (12 h) + estado em memória com CSRF nas
  mutações; reiniciar o painel encerra essa sessão curta. É separada da
  sessão SSO Discord do usuário, que é persistente/rolante no servidor.
- Bloqueio temporário após 5 senhas erradas em 5 minutos (`429`);
  usuário inexistente e senha errada têm a mesma resposta (`401`).

### Primeiro usuário e gestão

```bash
PYTHONPATH=src python3 -m mabgeek_discord panel-admin create dohko --profile admin
# pede a senha em prompt oculto (getpass), duas vezes
PYTHONPATH=src python3 -m mabgeek_discord panel-admin list
PYTHONPATH=src python3 -m mabgeek_discord panel-admin reset-password dohko
PYTHONPATH=src python3 -m mabgeek_discord panel-admin disable|enable|delete dohko
```

Depois, quem tem a funcionalidade `users.manage` gerencia **tudo** pela
própria tela — as quatro telas de CRUD da administração do time:

- **Usuários** — listar, criar, editar (perfil, desativar, trocar senha;
  em branco mantém) e excluir. Guardas: ninguém exclui a si mesmo nem o
  último usuário ativo com `users.manage`.
- **Perfis** — listar, criar, editar (nome, descrição, permissões,
  ativo/inativo) e excluir. O código é imutável e perfil em uso por
  algum usuário não pode ser excluído.
- **Permissões** — idem, agrupando funcionalidades; permissão em uso
  por algum perfil não pode ser excluída.
- **Funcionalidades** — idem; funcionalidade liberada por alguma
  permissão não pode ser excluída.

API equivalente: `GET|POST /api/admin/users|profiles|permissions|features`
e `PUT|DELETE /api/admin/<coleção>/<usuário-ou-código>` (mutações com
CSRF; toda mudança entra na auditoria). Os cadastros persistem no mesmo
backend do restante da Sophia (coleções/tabelas `profiles`,
`permissions`, `features` de [data-model.md](data-model.md)); com os
três vazios, o catálogo padrão é semeado na subida do painel.

### RBAC: usuário → perfil → permissões por funcionalidade

Perfis, permissões e funcionalidades são **cadastros editáveis** (telas
de CRUD acima), não código: a funcionalidade efetiva do usuário é a
união das funcionalidades ativas das permissões ativas do perfil dele, e
vale já no próximo login/requisição. Catálogo padrão semeado:

| Perfil | Funcionalidades efetivas (resumo) |
|---|---|
| `admin` | painel completo, time, eventos e `users.manage` |
| `operator` | `dashboard.view`, `events.view` (+ leitura do painel) |
| `auditor` | `events.view` |
| `viewer` | `dashboard.view` (+ leitura do painel) |
| `developer` / `project_manager` | ver catálogo em `bot/registry.py` |

Cada rota exige a funcionalidade (`overview` → `dashboard.view`,
`events` → `events.view`, CRUDs → `users.manage`); sem ela, `403` e
evento `admin.permission_denied`. A tela esconde as seções sem
permissão, mas a conferência de verdade é no back-end.

Só IDs de usuário do Discord listados em `SOPHIA_ADMIN_USER_IDS`
(separados por vírgula), definidos **no ambiente** do processo do painel —
nunca no código:

```bash
export SOPHIA_ADMIN_USER_IDS="123456789012345678,987654321098765432"
```

Como descobrir um ID: Discord → Configurações → Avançado → ativar o
**Modo de desenvolvedor**, depois botão direito no usuário → **Copiar ID**.

- Variável vazia/ausente = **ninguém** acessa a visão do time.
- Usuário logado fora da lista recebe `403` nas rotas `/api/admin/*` e a
  tentativa fica registrada como evento `admin.access_denied`.
- Sem login, `401`. A visão pública não muda para ninguém.
- O botão **🔒 Administração do time** só aparece na tela para quem está
  na lista (`is_admin` no `GET /api/me`), mas a autorização de verdade é
  sempre conferida no back-end.

## Dashboard de status

`GET /api/admin/overview` (sessão + admin) devolve:

- **Painel**: no ar, tempo no ar, requisições e erros 5xx (mesmas
  métricas do Prometheus, [monitoring.md](monitoring.md)).
- **Bot**: sonda REST no Discord (listar servidores do bot) — prova
  token/rede e conta os servidores com a Sophia, além da presença
  configurada. Não prova a presença no Gateway; isso segue no Discord e
  no log do processo do bot. Se a sonda falhar, o dashboard mostra o
  status degradado em vez de quebrar.
- **Bancos/persistência**: backend em uso (`json`/`mongodb`/`sql`/
  `hybrid`) e se MongoDB/relacional estão configurados — sem URIs/senhas.
- **Totais**: servidores com a Sophia, configurações, painéis de cargos
  por reação, botões de cargo, eventos registrados e admins configurados.
- **Servidores**: todos os conhecidos (com a Sophia e/ou com
  configuração), com prefixo, comandos ligados/desligados e contagens.
- **Eventos recentes**: os últimos 20 do registro.

## Registro de eventos (auditoria)

Tudo que acontece no painel vira evento persistido — **quem fez o quê,
quando, em qual servidor**:

| Ação | Quando |
|---|---|
| `auth.login` / `auth.login_failed` / `auth.logout` | entrada/saída do painel |
| `guild.config_updated` | salvou preferências/boas-vindas/despedida (campos alterados) |
| `guild.button_roles_updated` | salvou botões de cargo |
| `reaction_panel.created` / `.updated` / `.deleted` / `.published` | painéis de cargos por reação |
| `admin.access_denied` | tentou abrir a área do time sem estar na lista |
| `admin.login` / `admin.login_failed` / `admin.logout` | login usuário/senha do time |
| `admin.user_created` / `.user_updated` / `.user_deleted` | gestão de usuários |
| `admin.profile_*` / `.permission_*` / `.feature_*` | CRUD de perfis/permissões/funcionalidades |
| `admin.permission_denied` | perfil sem a permissão da funcionalidade |
| `panel.error` | erro 5xx do painel (método, rota, status) |

Consulta: `GET /api/admin/events?limit=100&action=<ação>&guild_id=<id>`
(só time; `limit` de 1 a 500). Na tela, o filtro por ação faz a mesma
consulta.

Segurança do registro: detalhes passam por sanitização — chaves com
`token`/`secret`/`password`/`senha`/`authorization`/`cookie` são
descartadas e textos são truncados. Token do bot, Client Secret e token
de acesso do usuário **nunca** entram na auditoria. Falha ao gravar um
evento não derruba a operação do usuário.

## Persistência

A auditoria usa o **mesmo backend** do restante da Sophia
([database.md](database.md)):

- `json`: arquivo `SOPHIA_AUDIT_EVENTS_FILE` (padrão `audit_events.json`),
  na mesma pasta do painel/bot.
- `mongodb`: coleções `audit_events` e `admin_users` (só hashes).
- `sql`: tabelas `audit_events` e `admin_users`.
- `hybrid`: tabelas no relacional (auditoria e contas são tabulares).
- `json`: `SOPHIA_AUDIT_EVENTS_FILE` e `SOPHIA_ADMIN_USERS_FILE`
  (padrão `admin_users.json`; proteja com `chmod 600`).

## Limitações atuais

- A sonda do bot é REST; saúde do Gateway segue presença/log/`!ping` e o
  monitoramento Prometheus/Grafana.
- Eventos do **bot** (comandos, reações, entrada/saída de membros) ainda
  não entram neste registro — hoje é o registro de tudo que acontece no
  **painel**; unificar os dois é evolução futura.
- Sem retenção/expiração automática: o registro cresce; arquivar/limpar é
  operação manual no banco/arquivo por enquanto.
