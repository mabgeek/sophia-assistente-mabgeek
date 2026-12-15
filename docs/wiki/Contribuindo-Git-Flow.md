# Contribuindo e Git Flow

## Padrão do time

- [Git Flow](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/GIT-FLOW.md) — modelo de branches em uma página.
- [Padrão de desenvolvimento](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/development-standard.md) —
  documento completo aprovado: Git Flow, design patterns, qualidade.
- [Como contribuir](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/contributing.md) — do card do Trello ao
  merge, checklist de PR.
- [Time e papéis](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/team-and-roles.md) — quem aprova o quê.

## Fluxo resumido

1. **Card no Trello** para tudo; impedimento vai para **Bloqueados**.
2. Branch a partir da `develop` (`feature/…`, `docs/…`, `fix/…`).
3. Código em camadas (Ports & Adapters), testes sem rede/token real,
   documentação no mesmo PR, nenhum segredo.
4. **PR para a `develop`**; o Tech Leader (Dohko) revisa e aprova;
   merge com **squash** só depois da aprovação.
5. `main` é a linha estável; release sai por branch `release/x.y.z`
   com versão e [CHANGELOG](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/CHANGELOG.md) atualizados.

## Papéis

- **Dohko — Tech Leader:** code review, padrão do código-fonte,
  aprovação de PRs e direção técnica.
- **Sr. Cléo:** palavra final em produto/negócio e administrador do
  repositório (ex.: ativar o workflow de CI, proteção de branches).
- **Nones Bezerra:** Gerente de Projetos da divisão.
