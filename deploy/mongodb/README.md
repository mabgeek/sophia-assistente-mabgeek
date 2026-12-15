# MongoDB da Sophia — scripts de inicialização

Modelo completo (MER, coleções, índices, validadores e decisões em aberto)
em [`docs/data-model.md`](../../docs/data-model.md). Decisão final do
MER/SGBD: Cléo Gomes e Michel Piroutek
([card no Trello](https://trello.com/c/n7cjaybM)).

## Arquivos

- `init.js` — cria as coleções (se não existirem), aplica os validadores
  JSON Schema (`collMod`, `validationLevel: "moderate"`), cria os índices
  e semeia o catálogo RBAC padrão (funcionalidades → permissões → perfis).
  **Idempotente**: rodar de novo não apaga nem duplica nada. Não cria
  usuário de administração nem senha.
- `verify.js` — somente leitura: lista coleções esperadas, contagens e
  índices, sem imprimir documento nenhum.

O banco vem de `SOPHIA_MONGODB_DATABASE` (padrão `sophia`), igual ao app.
Nenhum segredo nestes arquivos: URI/senha só no ambiente.

## Rodar com o Docker Compose atual

Com a stack no ar (`docker compose up -d`, MongoDB saudável):

```bash
docker compose exec -T mongodb mongosh --quiet \
  -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
  --authenticationDatabase admin \
  < deploy/mongodb/init.js

docker compose exec -T mongodb mongosh --quiet \
  -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" \
  --authenticationDatabase admin \
  < deploy/mongodb/verify.js
```

As variáveis são as do `.env` do Compose. Fora do Compose (Atlas/VM),
aponte o `mongosh` para a URI do ambiente:

```bash
mongosh "$SOPHIA_MONGODB_URI" deploy/mongodb/init.js
```

> Scripts em `/docker-entrypoint-initdb.d/` da imagem `mongo` só rodam na
> primeira inicialização, com o volume vazio. Para o volume que já existe,
> rode o `init.js` manualmente como acima.

## Primeiro usuário de administração

Depois do `init.js` (ou sem ele: o comando semeia o RBAC também), crie o
usuário com senha pedida sem aparecer na tela — guardada só como hash
PBKDF2:

```bash
PYTHONPATH=src python3 -m mabgeek_discord panel-admin create <username>
# opções: --profile admin|developer|project_manager|viewer (repetível)
#         --team-member-id <id do membro do time>
```

O comando usa o backend do ambiente (`SOPHIA_STORAGE_BACKEND`,
`SOPHIA_MONGODB_URI`, …), igual ao bot e ao painel.
