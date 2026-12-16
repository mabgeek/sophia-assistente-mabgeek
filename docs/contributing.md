# Como contribuir

Fluxo prático para sair de um card do Trello e chegar ao merge, seguindo o
padrão aprovado. O documento normativo completo é o
[development-standard.md](development-standard.md); o resumo de branches é o
[GIT-FLOW.md](../GIT-FLOW.md).

## Regras da casa (resumo)

- **Tudo ganha cartão** no board “MAB GEEK — Desenvolvimento”. Sem card, sem código.
- **Repositório oficial:** `mabgeek/sophia-assistente-mabgeek`.
- **Código em inglês** (identificadores, branches, commits); documentação e
  comentários em pt-BR.
- **Segredo fora do git:** token, URL de webhook e `.env` nunca entram em
  commit, PR, card ou chat.
- **Dohko (Tech Leader) revisa e aprova; Muse coordena.** O merge em `develop`/`main` depende da aprovação do Tech Leader
  (ou de quem ele delegar). O Sr. Cléo mantém a palavra final em decisões de produto/negócio.

## Do card ao merge, passo a passo

### 1. Pegar o card

Escolha um card em **A fazer (sprint)**, confirme que é seu e mova para
**Fazendo**, comentando o plano curto.

### 2. Criar a branch (Git Flow)

```bash
git checkout develop
git pull origin develop
git checkout -b feature/17-embed-generator
```

| Situação | Branch | Sai de | PR para |
|---|---|---|---|
| Funcionalidade nova | `feature/<cartao>-<slug>` | `develop` | `develop` |
| Bug fora de produção | `bugfix/<cartao>-<slug>` | `develop` | `develop` |
| Manutenção/docs/importação | `chore/<descricao>` ou `docs/<descricao>` | `develop` | `develop` |
| Fechar versão | `release/<versao>` | `develop` | `main` + `develop` |
| Urgência em produção | `hotfix/<cartao>-<slug>` | `main` | `main` + `develop` |

Slug curto, em inglês, minúsculas com hífen. Comente a branch no card.

### 3. Desenvolver e commitar (Conventional Commits)

```text
feat(embeds): add components builder with Discord limit validation

Refs: Trello #17
```

- Tipos: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `ci`, `style`.
- Descrição curta, em inglês, no imperativo; um commit = uma mudança lógica.
- Referencie o card no rodapé: `Refs: Trello #<numero>`.
- Rode os testes e o lint antes de subir (ver [getting-started.md](getting-started.md)).

### 4. Abrir o pull request

- Título no padrão do commit principal: `feat(embeds): add embed generator via webhooks (#17)`.
- Descrição respondendo **o quê, por quê, como testar**, com print/vídeo se
  tiver tela e link do card.
- PR pequeno (mirar até ~400 linhas); um PR resolve um card ou uma parte bem
  delimitada dele.
- Mova o card para **Revisão** e comente o link do PR nele.

### 5. Revisão e merge

- **Quem aprova:** Dohko, Tech Leader (code review, padrão do código-fonte e aprovação de PR). Autor não aprova o próprio PR; nos PRs do próprio Tech Leader, a revisão técnica é feita com a Muse e o Sr. Cléo pode dar a palavra final.
- Comentário de revisão se resolve com código ou justificativa registrada —
  nunca ignorando em silêncio.
- **Squash merge** para `feature/*`/`bugfix/*` → `develop`; **merge commit**
  para `release/*`/`hotfix/*` → `main` e de volta para `develop`.
- **Patch notes na mesma entrega:** o PR já nasce com a entrada em
  `docs/patch-notes.md` (bloco "Não lançado") e a linha no `CHANGELOG.md`.
  Vale para toda atualização/merge — funcionalidade, correção, documentação,
  infraestrutura e processo; sem impacto para o cliente, marque **Interno**.
  Sem entrada, o revisor bloqueia o merge.
- Depois do merge: apague a branch, confira a entrada dos patch notes e
  mova o card para **Concluído** com o resumo da entrega.

## Trello ↔ branch ↔ PR

- **1 card = 1 branch = 1 PR principal** (ou poucos PRs sequenciais do mesmo card).
- Commits referenciam o card; o PR linka o card; o card registra o link do PR.
- Avanço relevante vira **comentário no card**, não só conversa no chat.
- Decisão tomada fora do board (chat, e-mail, reunião) é registrada no card.

| Momento | Lista do Trello |
|---|---|
| Ideia/demanda registrada | **Backlog** |
| Priorizado para a sprint | **A fazer (sprint)** |
| Branch criada, desenvolvendo | **Fazendo** |
| PR aberto aguardando revisão | **Revisão** |
| Merge feito (e release, se aplicável) | **Concluído** |
| Impedimento (acesso, decisão, segredo, dependência) | **Bloqueados** |

## Impedimentos

Travou? Não fique parado em silêncio:

1. Crie/mova o card para **Bloqueados**.
2. Comente o motivo, **o que falta** e **de quem depende**.
3. Ao destravar, comente a resolução e volte o card para a lista anterior
   (ou **Concluído**, se o impedimento era o próprio card).

## Checklist de PR (copiar para a descrição)

```markdown
## O que muda
-

## Como testar
- [ ] Passo 1...
- [ ] Passo 2...

## Checklist
- [ ] Card do Trello referenciado e atualizado
- [ ] Testes novos/atualizados e passando
- [ ] Lint/format e tipagem sem erros
- [ ] Sem segredos, tokens ou .env no diff
- [ ] Documentação atualizada e **patch notes preenchidos** (`docs/patch-notes.md` + `CHANGELOG.md`) nesta entrega
- [ ] Print ou vídeo anexado (se tiver interface)
```

## Qualidade (atalho)

- Python: `pytest`, `ruff`/`black`, type hints + `mypy`.
- TypeScript: `strict: true`, `eslint`/`prettier`, `tsc --noEmit`.
- Testar primeiro domínio e casos de uso; integração externa com dublês,
  nunca com token de produção.
- Bug corrigido ganha teste que reproduz o bug.

Detalhes e justificativas no [development-standard.md](development-standard.md).
