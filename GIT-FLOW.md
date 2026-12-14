# Git Flow — Desenvolvimento MabGeek

Modelo de versionamento oficial do desenvolvimento da **MabGeek**, aprovado
pelo Sr. Cléo em 14/12/2026. Vale para a Sophia e demais projetos da Fábrica
de Software. O padrão completo (design patterns, qualidade, revisão) está em
[`docs/development-standard.md`](docs/development-standard.md).

## Branches permanentes

| Branch | Papel |
|---|---|
| `main` | Produção estável e protegida. Só recebe merge de `release/*` e `hotfix/*`, sempre com tag semântica (SemVer). |
| `develop` | Integração da sprint. Recebe `feature/*`, `bugfix/*` e `chore/*` via pull request revisado. |

## Branches temporárias

| Branch | Origem | Destino | Uso |
|---|---|---|---|
| `feature/<cartao>-<descricao>` | `develop` | `develop` | Nova funcionalidade, ligada ao card do Trello. Ex.: `feature/17-embed-generator`. |
| `bugfix/<cartao>-<descricao>` | `develop` | `develop` | Correção de defeito que não é urgente em produção. |
| `chore/<descricao>` | `develop` | `develop` | Tarefas de manutenção, documentação e importações. Ex.: `chore/import-sophia-source`. |
| `release/<versao>` | `develop` | `main` + `develop` | Preparação de versão: ajustes finais, `CHANGELOG.md` e tag `vX.Y.Z` no merge para a `main`. |
| `hotfix/<descricao>` | `main` | `main` + `develop` | Correção urgente em produção, com tag de patch. |

## Regras

1. **Nada de commit direto** em `main` ou `develop`: tudo entra via pull
   request, com code review e aprovação do Tech Leader (Dohko) ou de quem ele delegar.
2. **Um card, uma branch**: o nome da branch carrega o número do card do
   Trello sempre que houver card; o PR referencia o card e o card registra o
   link do PR.
3. **Conventional Commits**: `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`,
   `test:` — com escopo quando ajudar. Ex.:
   `feat(embed-generator): add components builder`.
4. **Testes antes do merge**: a suíte do projeto precisa passar; código
   comentado e versionado, nomenclatura internacional (identificadores em
   inglês).
5. **Clean Code, Design Patterns e SOLID** como referência de arquitetura
   (detalhes no padrão completo).
6. **Segredos fora do git**: tokens e chaves somente em variáveis de
   ambiente/cofre seguro, nunca em código, commit, card ou chat.
7. **Documentação no git**: README, CHANGELOG e documentos de processo
   versionados junto ao código.
8. **Impedimentos no Trello**: bloqueios viram card na lista “Bloqueados”,
   com o que falta e o que desbloqueia; avanços são comentados nos cards.

## Fluxo resumido

```text
feature/<cartao>-<descricao> ──PR──▶ develop ──▶ release/<versao> ──PR──▶ main (tag vX.Y.Z)
bugfix/<cartao>-<descricao>  ──PR──▶ develop            │
chore/<descricao>            ──PR──▶ develop            └── merge de volta na develop
hotfix/<descricao> (da main) ──PR──▶ main (tag) + develop
```

## Estado atual (14/12/2026)

- Branches `main` e `develop` criadas; `feature/17-embed-generator` e
  `chore/import-sophia-source` em uso, com PRs abertos para a `develop`.
- Pendente: proteção formal das branches `main`/`develop` nas configurações
  do repositório (requer administrador) e o primeiro ciclo de `release/*`.
