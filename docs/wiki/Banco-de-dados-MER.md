# Banco de dados e MER

## Modelo de dados (MER)

Proposta completa em [`docs/data-model.md`](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/data-model.md),
para definição final de Cléo Gomes e Michel Piroutek: MER conceitual/
lógico com diagrama `erDiagram` (Mermaid), cardinalidades e modelo
físico MongoDB (coleções, índices, validadores JSON Schema).

Entidades principais: servidor (guild), configuração, painel de cargos
por reação, botão de cargo, usuário Discord, sessão, auditoria,
template/agendamento de embed, **membro do time de desenvolvimento** e
o **RBAC** — **Usuário, Perfil, Permissão e Funcionalidade**
(usuário tem perfil, perfil tem permissões, permissão libera
funcionalidade).

## Persistência

Guia: [Banco de dados](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/database.md).

- Backends por ambiente: `json` (fallback local), `mongodb`, `sql`
  (SQLite da stdlib ou PostgreSQL via `psycopg`) e `hybrid`
  (documentos/config/painéis no MongoDB, dados tabulares no relacional).
- Seleção por `SOPHIA_STORAGE_BACKEND`, `SOPHIA_MONGODB_URI` e
  `SOPHIA_DATABASE_URL`; sem nada definido, cai para JSON.
- Scripts idempotentes de criação do MongoDB em `deploy/mongodb/`
  (coleções, validadores, índices e seed do catálogo RBAC — sem criar
  usuário/senha) e comando de CLI `rbac-seed`.
- URIs e senhas **nunca** são logadas nem versionadas: só ambiente.

## Em aberto

Decisões finais listadas no `data-model.md` (SGBD relacional definitivo,
retenção da auditoria, sessão persistida etc.) seguem com Cléo Gomes e
Michel Piroutek.
