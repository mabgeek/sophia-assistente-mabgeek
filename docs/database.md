# Banco de dados — MongoDB, relacional e fallback JSON

Decisão de arquitetura (Dohko): a Sophia usa **MongoDB** e um **banco
relacional** para armazenar os dados, com **JSON local como fallback** para
a VM atual. A camada é Ports & Adapters: os services só conhecem as portas
(`GuildConfigRepository`, `ReactionRoleRepository`,
`RoleBindingRepository`); os adaptadores ficam em `bot/storage.py` e a
escolha do backend é **só por variáveis de ambiente** — nenhum segredo no
código, nenhuma URI em log.

## Qual dado vai para qual banco

| Dado | Natureza | MongoDB | Relacional | JSON (fallback) |
|---|---|---|---|---|
| Configuração por servidor (prefixo, toggles, canais/textos de boas-vindas e despedida, …) | documento aninhado por servidor | coleção `guild_configs` (`_id` = guild_id) | tabela `guild_configs` | `guild_configs.json` |
| Painéis de cargos por reação (pares emoji → cargo, modo, mensagem) | documento aninhado por painel | coleção `reaction_role_panels` (`_id` = id do painel) | tabela `reaction_role_panels` | `reaction_roles.json` |
| Atribuições de botões de cargo (`sophia:role:<slug>` → cargo) | tabular, consultável | coleção `button_role_bindings` (`_id` = custom_id) | tabela `button_role_bindings` | `button_roles.json` |
| Módulos por servidor: configuração de moderação/suporte/conteúdo/voz, tickets de suporte, anúncios e casos de moderação | documentos por agregado (`bot/guild_modules.py`) | coleções `guild_module_configs`, `support_tickets`, `announcements`, `moderation_cases` | tabelas homônimas | seções de `registry.json` |
| Cadastros/RBAC: time de desenvolvimento, usuários de administração (usuário/senha em hash), perfis, permissões, funcionalidades, usuários Discord, sessões persistentes, estado/preferências do usuário, auditoria, templates e agendamentos de embed | documentos por agregado (`bot/registry.py`) | coleções `team_members`, `admin_users`, `profiles`, `permissions`, `features`, `users`, `panel_sessions`, `panel_states`, `audit_events`, `embed_templates`, `scheduled_messages` | tabelas homônimas | seções de `registry.json` (`SOPHIA_REGISTRY_FILE`) |

O modelo completo (MER, coleções, índices, validadores, RBAC usuário →
perfis → permissões → funcionalidades e decisões em aberto para Cléo Gomes
e Michel Piroutek) está em [data-model.md](data-model.md); os scripts de
criação idempotentes do MongoDB ficam em
[`deploy/mongodb/`](../deploy/mongodb/) (`init.js` cria coleções,
validadores e índices e semeia o catálogo RBAC, sem criar usuário/senha).
Primeiro usuário de administração:
`python -m mabgeek_discord panel-admin create <username>` (senha pedida sem
aparecer, guardada só como hash PBKDF2).

No modo **`hybrid`** (recomendado em produção, e o escolhido
automaticamente quando as duas URIs estão definidas): documentos
(configuração e painéis) no **MongoDB** e botões tabulares no
**relacional**. Nos modos `mongodb`/`sql`, tudo vai para um banco só.

No relacional, cada tabela tem `id` (chave primária), `guild_id`
(indexável) e `payload` (JSON do agregado): o domínio continua sendo a
fonte da verdade e a migração SQLite → PostgreSQL é só trocar a URL. As
tabelas são criadas automaticamente (`CREATE TABLE IF NOT EXISTS`) na
subida do bot/painel — não há migração manual nesta etapa.

## Variáveis de ambiente

| Variável | Para quê |
|---|---|
| `SOPHIA_STORAGE_BACKEND` | `json` (padrão/fallback), `mongodb`, `sql` ou `hybrid`. Sem ela: as duas URIs → `hybrid`; só uma → aquele banco; nenhuma → `json` |
| `SOPHIA_MONGODB_URI` | URI do MongoDB (pode conter senha: só no ambiente, nunca no código/log) |
| `SOPHIA_MONGODB_DATABASE` | Nome do banco Mongo (padrão `sophia`) |
| `SOPHIA_DATABASE_URL` | `sqlite:///caminho.db` ou `postgresql://usuario:senha@host:5432/banco` |
| `SOPHIA_GUILD_CONFIGS_FILE` / `SOPHIA_REACTION_ROLES_FILE` / `SOPHIA_BUTTON_ROLES_FILE` / `SOPHIA_REGISTRY_FILE` | Arquivos do fallback JSON (mesmos caminhos no bot e no painel) |

Bot e painel precisam apontar para o **mesmo backend** (mesmas variáveis
nos dois processos), senão o painel salva num lugar e o bot lê de outro.
Sessões (`panel_sessions`, validade rolante de 7 dias, tokens OAuth
criptografados, TTL no MongoDB) e estado do usuário (`panel_states`:
servidor/módulo/breadcrumb/tema/idioma, sem TTL) vivem nesse backend:
reiniciar o painel não desloga nem perde o estado salvo. Dado não salvo
pelo cliente não é persistido em lugar nenhum — sem rascunho local
recuperável (regra do Dohko).

Drivers são dependências **opcionais** e importados preguiçosamente:

```bash
pip install ".[bot,mongo]"      # MongoDB (pymongo)
pip install ".[bot,postgres]"   # PostgreSQL (psycopg); SQLite é stdlib
```

Sem driver/banco configurado, a Sophia roda como hoje na VM: só stdlib +
JSON compartilhado.

## Subir cada banco

### JSON (fallback atual da VM)

Nada a subir: sem nenhuma variável de banco, bot e painel compartilham os
arquivos JSON na pasta de trabalho (escrita atômica, recarregados a cada
operação). Bom para um processo só; para hospedagem definitiva, use os
bancos abaixo.

### MongoDB

Com Docker:

```bash
docker run -d --name sophia-mongo -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=sophia \
  -e MONGO_INITDB_ROOT_PASSWORD=<senha-forte> \
  -v sophia-mongo-data:/data/db mongo:7
export SOPHIA_MONGODB_URI="mongodb://sophia:<senha-forte>@127.0.0.1:27017/?authSource=admin"
export SOPHIA_MONGODB_DATABASE="sophia"
```

Ou use um MongoDB Atlas: copie a connection string do cluster para
`SOPHIA_MONGODB_URI` (libere o IP da VM/servidor no Atlas).

### Relacional — SQLite (simples, um arquivo)

```bash
export SOPHIA_DATABASE_URL="sqlite:///sophia.db"   # relativo à pasta de trabalho
```

### Relacional — PostgreSQL

Com Docker:

```bash
docker run -d --name sophia-postgres -p 5432:5432 \
  -e POSTGRES_USER=sophia -e POSTGRES_PASSWORD=<senha-forte> \
  -e POSTGRES_DB=sophia -v sophia-postgres-data:/var/lib/postgresql/data \
  postgres:16
export SOPHIA_DATABASE_URL="postgresql://sophia:<senha-forte>@127.0.0.1:5432/sophia"
pip install ".[postgres]"
```

### Hybrid (MongoDB + relacional)

Defina as duas URIs (e, se quiser explicitar,
`SOPHIA_STORAGE_BACKEND=hybrid`) nos **dois** processos — bot e painel:

```bash
export SOPHIA_MONGODB_URI="mongodb://..."
export SOPHIA_DATABASE_URL="postgresql://..."
# subir bot e painel como sempre (docs/vm-guide.md)
```

O log de subida confirma o backend escolhido
(`Persistência da Sophia: backend hybrid`), sem revelar URI/senha. O
`--check` da CLI também mostra `storage_backend` e se cada URI está
configurada (nunca o valor).

## Testes

Sem exigir banco real: MongoDB é testado com coleção falsa (mesma
interface mínima do pymongo), o relacional com SQLite em arquivo
temporário, e a fábrica/seleção de backend por ambiente com fakes
(`tests/test_storage.py`).


## Acesso por perfil (quem pode acessar o banco)

Quem pode acessar MongoDB/PostgreSQL em cada ambiente — **QA, arquitetos, Tech Leader (TL), sustentação e DBA** — está em [Acesso ao banco por perfil](database-access-by-role.md): matriz por ambiente, aprovação, emergência, revisão/revogação e o fluxo em que a **infraestrutura provê** o acesso aprovado. **Sem credenciais** nesse documento nem neste: aqui só aparecem nomes de variáveis e exemplos com marcador (`<senha-forte>`), nunca valores reais.
