# Padrão de Desenvolvimento — MabGeek

**Divisão de Desenvolvimento de Sistemas · Fábrica de Software (Python + TypeScript)**

- **Status:** proposta para revisão e aprovação do Sr. Cléo Gomes
- **Referência no Trello:** card “Definir padrões da Fábrica de Software (Python + TypeScript)”
- **Projeto de referência:** Sophia — Assistente Mab Geek (bot Discord + Painel Web), v0.7.0
- **Stack oficial:** Python no back-end, TypeScript no front-end

> Este documento formaliza o que já é praticado na casa — Git Flow e design patterns — e o que já está registrado no onboarding: código comentado e versionado, nomenclatura internacional (código em inglês), documentação no git e no Dropbox, impedimentos na lista **Bloqueados**, avanços registrados nos cartões do Trello. **Muse coordena; Cléo Gomes aprova.**

---

## 1. Objetivo e princípios

### 1.1 Objetivo

Garantir que qualquer pessoa da equipe — hoje, principalmente Dooko (desenvolvedor fullstack) com coordenação da Muse — consiga:

1. Pegar um card do Trello e saber exatamente **de qual branch sair, como commitar, como abrir o PR e para onde ele volta**.
2. Manter a `main` sempre em estado publicável (é o que roda em produção — hoje, a Sophia no ambiente do Sr. Cléo; amanhã, VM/AWS).
3. Escrever código Python e TypeScript com a **mesma cara** em todos os projetos: camadas claras, padrões conhecidos, testes e documentação.
4. Rastrear tudo: **card ↔ branch ↔ commits ↔ PR ↔ release**, sem depender da memória de ninguém.

### 1.2 Princípios

| Princípio | O que significa na prática |
|---|---|
| **Tudo ganha cartão** | Nenhum trabalho começa sem card no Trello. Achou um bug ou teve uma ideia no meio do caminho? Cria o card primeiro, desenvolve depois. |
| **Nomenclatura internacional** | Código, branches, commits, arquivos e identificadores em **inglês**. Comentários e documentação podem ser em pt-BR, claros e objetivos. |
| **Código comentado e versionado** | Comentar o *porquê*, não o *o quê*. Tudo que importa está no git — nada de “versão final2” solta no desktop. |
| **Documentação no git e no Dropbox** | README/CHANGELOG/DAS versionados no repositório; cópia de referência no Dropbox, conforme o processo atual. |
| **Impedimento é visível** | Travou? Card vai para **Bloqueados** com o motivo comentado. Nunca ficar parado em silêncio. |
| **Avanço registrado** | Progresso relevante é comentado no card (o que foi feito, o que falta, links de PR). |
| **Pequeno e revisável** | PRs pequenos, commits atômicos, uma responsabilidade por função/classe/módulo. |
| **Segredo fora do git** | Token, chave e senha **nunca** entram em commit, PR, card ou chat. `.env` local + cofre seguro. |

---

## 2. Git Flow

Adotamos o **Git Flow clássico**, adaptado ao tamanho da equipe: duas branches permanentes e branches temporárias com vida curta.

### 2.1 Branches permanentes

| Branch | Papel | Regra de ouro |
|---|---|---|
| `main` | Produção. Cada commit aqui é uma versão publicada (com tag). | **Nunca** commitar direto. Só recebe merge de `release/*` e `hotfix/*`. |
| `develop` | Integração. É onde as funcionalidades da próxima versão se encontram. | **Nunca** commitar direto. Só recebe merge de `feature/*`, `bugfix/*`, `release/*` e `hotfix/*` via PR. |

### 2.2 Branches temporárias

| Branch | Sai de | Volta para | Quando usar |
|---|---|---|---|
| `feature/<card>-<slug>` | `develop` | `develop` | Funcionalidade nova ou evolução (a maioria dos cards). |
| `bugfix/<card>-<slug>` | `develop` | `develop` | Correção de bug que ainda **não** está em produção. |
| `release/<versão>` | `develop` | `main` **e** `develop` | Fechamento de versão: só ajustes finais, versão e CHANGELOG. Sem funcionalidade nova. |
| `hotfix/<card>-<slug>` | `main` | `main` **e** `develop` | Correção urgente em produção (ex.: bot fora do ar, chave exposta). |
| `support/<versão>` | tag antiga | — | **Só se** um dia precisarmos manter uma versão antiga em paralelo (ex.: Sophia v0.7.x enquanto a v1.0 nasce). Hoje: não usar. |

### 2.3 Nomenclatura de branches

Formato: `<tipo>/<número-do-card>-<slug-em-ingles>`

- O número é o do card no Trello (o número que aparece na URL do card).
- Slug curto, em inglês, minúsculas, separado por hífen. Sem acento, sem espaço, sem nome de pessoa.

```text
feature/17-embed-generator
feature/24-sophia-onboarding-docs
bugfix/31-webhook-timeout
release/0.8.0
hotfix/42-exposed-token-rotation
```

❌ Evitar: `nova-feature`, `dooko-teste`, `feature/EmbedsDoDiscord`, `ajustes-finais-agora-vai`.

### 2.4 Proteção de branches

No GitHub, `main` e `develop` devem ter branch protection:

- Exigir Pull Request para merge (sem push direto).
- Exigir pelo menos **1 aprovação** (Sr. Cléo ou quem ele delegar).
- Exigir checks de CI verdes (testes + lint) antes do merge.
- Bloquear force-push e exclusão das branches permanentes.
- `main`: exigir também que a versão tenha tag após o merge de release/hotfix.

### 2.5 Diagrama do fluxo

```mermaid
gitGraph
    commit id: "v0.7.0" tag: "v0.7.0"
    branch develop
    checkout develop
    commit id: "integrate"
    branch feature/17-embed-generator
    commit id: "feat: builder"
    commit id: "feat: preview"
    checkout develop
    merge feature/17-embed-generator
    branch release/0.8.0
    commit id: "chore: bump 0.8.0"
    checkout main
    merge release/0.8.0 tag: "v0.8.0"
    checkout develop
    merge release/0.8.0
    checkout main
    branch hotfix/42-token-rotation
    commit id: "fix: rotate token"
    checkout main
    merge hotfix/42-token-rotation tag: "v0.8.1"
    checkout develop
    merge hotfix/42-token-rotation
```

Em texto, o ciclo de uma funcionalidade é:

```text
develop ──► feature/17-embed-generator ──► PR ──► develop ──► release/0.8.0 ──► main (tag v0.8.0)
                                                              └──────────────► develop (merge de volta)
main ──► hotfix/42-token-rotation ──► main (tag v0.8.1) + develop
```

### 2.6 Fluxo passo a passo (com comandos)

**a) Começar uma funcionalidade a partir de um card**

```bash
git checkout develop
git pull origin develop
git checkout -b feature/17-embed-generator
```

**b) Trabalhar com commits atômicos** (ver seção 3)

```bash
git add src/embeds/builder.py tests/test_builder.py
git commit -m "feat(embeds): add embed builder with field validation" -m "Refs: Trello #17"
git push -u origin feature/17-embed-generator
```

**c) Manter a branch atualizada** (se a `develop` andou)

```bash
git fetch origin
git merge origin/develop   # ou rebase, se a branch ainda é só sua
```

**d) Abrir o PR** `feature/17-embed-generator → develop`, preencher o checklist (seção 4), mover o card para **Revisão** e comentar o link do PR no card.

**e) Após aprovação e merge**, apagar a branch remota e local:

```bash
git checkout develop
git pull origin develop
git branch -d feature/17-embed-generator
```

**f) Fechar uma versão (release)**

```bash
git checkout develop && git pull
git checkout -b release/0.8.0
# só ajustes finais: versão, CHANGELOG, docs
git commit -am "chore(release): bump version to 0.8.0"
# PR release/0.8.0 -> main; após merge:
git checkout main && git pull
git tag -a v0.8.0 -m "Sophia v0.8.0"
git push origin v0.8.0
# e PR/merge de volta: release/0.8.0 -> develop
```

**g) Correção urgente em produção (hotfix)**

```bash
git checkout main && git pull
git checkout -b hotfix/42-exposed-token-rotation
git commit -am "fix(security): rotate exposed bot token"
# PR hotfix -> main (tag v0.8.1) e merge de volta para develop
```

### 2.7 Exemplo aplicado: card atual do gerador de embeds

- **Card:** “[SOPHIA] Gerador de embeds via webhooks” (#17), hoje em **Fazendo**.
- **Branch:** `feature/17-embed-generator`, criada a partir da `develop`.
- **Commits** (exemplos):
  - `feat(embeds): add embed builder with Discord limit validation`
  - `feat(embeds): add live preview and webhook sender`
  - `test(embeds): cover payload builder and validation rules`
  - `docs(embeds): document webhook usage and security notes`
- **PR:** `feature/17-embed-generator → develop`, com print do preview e checklist; card move para **Revisão**.
- **Release:** entra na próxima versão (ex.: `release/0.8.0` → `main`, tag `v0.8.0`), com entrada no CHANGELOG.
- **Se algo quebrar em produção** depois do lançamento: `hotfix/<card>-<slug>` a partir da `main`, nunca “consertar direto na main”.


---

## 3. Commits — Conventional Commits

Formato:

```text
<tipo>(<escopo>): <descrição curta em inglês, no imperativo>

[corpo opcional: o porquê da mudança]

[rodapé opcional: Refs: Trello #17 / BREAKING CHANGE: ...]
```

### 3.1 Tipos permitidos

| Tipo | Uso |
|---|---|
| `feat` | Funcionalidade nova |
| `fix` | Correção de bug |
| `docs` | Só documentação |
| `refactor` | Mudança interna sem alterar comportamento |
| `test` | Testes novos ou corrigidos |
| `chore` | Manutenção (versão, dependências, arquivos de config) |
| `perf` | Melhoria de desempenho |
| `ci` | Pipeline/CI |
| `style` | Formatação que não muda lógica (preferir deixar para o formatador) |

**Escopo** = módulo afetado, em inglês: `embeds`, `bot`, `panel`, `trello`, `discord`, `auth`, `release`…

### 3.2 Regras

- Descrição com até ~72 caracteres, sem ponto final, no imperativo (“add”, não “added/adding”).
- **Referenciar o card** no rodapé: `Refs: Trello #17`.
- **Commits atômicos:** um commit = uma mudança lógica completa e testável. Se a descrição precisa de “e” (“add builder and fix login”), são dois commits.
- Nunca commitar: `.env`, token, chave, `node_modules`, `__pycache__`, build gerado, arquivo pessoal. O `.gitignore` do projeto é a primeira linha de defesa — conferir antes do primeiro commit.
- Mudança incompatível: `feat(panel)!: ...` + rodapé `BREAKING CHANGE: <o que quebra e como migrar>`.

### 3.3 Exemplos

✅ Bons:

```text
feat(embeds): add webhook sender with error handling
fix(bot): reconnect gateway after session timeout
docs(readme): document local setup with Docker
refactor(trello): extract card mapper from service layer
test(embeds): validate Discord field limits
chore(release): bump version to 0.8.0
```

❌ Ruins:

```text
update
fix bug
ajustes
WIP
feat: várias coisas novas e correções
final agora vai
```

---

## 4. Pull Requests e code review

### 4.1 Para onde cada PR vai

| Origem | Destino | Observação |
|---|---|---|
| `feature/*`, `bugfix/*` | `develop` | Fluxo normal da sprint. |
| `release/*` | `main` **e depois** `develop` | Dois merges: publica e devolve os ajustes de release para a integração. |
| `hotfix/*` | `main` **e depois** `develop` | Idem: corrige produção sem perder a correção na próxima versão. |

### 4.2 Tamanho e qualidade do PR

- **Pequeno é melhor:** mirar até ~400 linhas alteradas por PR. Passou disso, quebrar em PRs menores (ex.: builder → preview → envio, em três PRs encadeados ou sequenciais).
- Um PR resolve **um card** (ou uma parte bem delimitada dele). Nada de “aproveitei e mexi em outra coisa”.
- Título do PR segue o mesmo padrão do commit principal: `feat(embeds): add embed generator via webhooks (#17)`.
- Descrição do PR responde: **o quê, por quê, como testar, prints/vídeo se tiver tela, link do card**.

### 4.3 Checklist de PR (copiar para a descrição)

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

### 4.4 Revisão e aprovação

- **Quem aprova:** Sr. Cléo Gomes (ou quem ele delegar explicitamente). Muse coordena o fluxo — prepara, revisa tecnicamente e registra — mas a palavra final de merge em `develop`/`main` é da aprovação definida aqui.
- Autor não aprova o próprio PR.
- Comentário de revisão se resolve com código ou com justificativa registrada no PR — nunca ignorando em silêncio.
- PR aprovado + CI verde = merge liberado. Card sai de **Revisão** para **Concluído** (ou volta para **Fazendo** se pedir ajuste).

### 4.5 Squash ou merge commit?

**Recomendação: squash merge para `feature/*`/`bugfix/*` → `develop`; merge commit para `release/*`/`hotfix/*` → `main` e de volta para `develop`.**

Justificativa:

- **Squash na feature** mantém a `develop` com histórico limpo: um commit por card, fácil de ler, reverter e gerar CHANGELOG. Os commits de trabalho (“wip”, ajustes de revisão) não poluem o histórico principal.
- **Merge commit na release/hotfix** preserva o ponto exato em que a versão foi fechada e facilita rastrear o que entrou em cada tag — importante para auditoria e para o merge de volta à `develop` não gerar conflito/confusão.
- Em ambos os casos, apagar a branch após o merge.

> ⚠️ Ponto para o Sr. Cléo validar (ver seção 10): se a preferência da casa for preservar todos os commits da feature, trocamos o squash por merge commit também nas features — o importante é ser **um padrão só**.

---

## 5. Versionamento e releases

### 5.1 SemVer

Versões no formato **MAJOR.MINOR.PATCH** (`v0.8.0`):

- **MAJOR**: mudança incompatível (quebra uso/integração existente).
- **MINOR**: funcionalidade nova compatível (ex.: gerador de embeds entra → `0.7.0` vira `0.8.0`).
- **PATCH**: correção compatível (hotfix → `0.8.1`).
- Enquanto estivermos em `0.x`, a MINOR pode conter ajustes maiores — mas sempre documentados no CHANGELOG.

### 5.2 Tags

- Toda versão publicada ganha tag anotada na `main`: `vX.Y.Z`.
- Tag é imutável: errou a release, publica-se nova versão — nunca move a tag.

### 5.3 CHANGELOG

Seguir o formato **Keep a Changelog**, no arquivo `CHANGELOG.md` na raiz do repositório, em pt-BR, com seções `Adicionado`, `Alterado`, `Corrigido`, `Removido`, `Segurança` e uma seção `[Não publicado]` no topo, alimentada a cada PR relevante.

### 5.4 Patch notes

**Regra (Dohko, 2026-12-16): a cada nova atualização/merge, preencher o
documento de patch notes (`docs/patch-notes.md`) na mesma entrega**, junto da
linha no `CHANGELOG.md`. Vale para funcionalidade, correção, documentação,
infraestrutura e processo; mudança sem impacto para o cliente entra marcada
como **Interno**. Patch notes fazem parte da definição de pronto: o revisor
bloqueia o merge se a entrada estiver faltando. Na release, o bloco "Não
lançado" vira a versão publicada e um bloco novo nasce no topo.

```markdown
## [Não publicado]
### Adicionado
- Gerador de embeds via webhooks (builder, preview e envio). (#17)

## [0.7.0] - 2026-12-13
### Adicionado
- Comandos por menção, Painel Web local e integração com Trello.
```

### 5.4 Processo de release (resumo)

1. Sprint fecha → cria `release/X.Y.Z` a partir da `develop`.
2. Na release: só correção de bug de fechamento, bump de versão e CHANGELOG. Funcionalidade nova espera a próxima.
3. PR `release/X.Y.Z → main`, aprovação, merge, **tag `vX.Y.Z`**.
4. Merge de volta `release/X.Y.Z → develop`.
5. Publicar (deploy/VM/AWS conforme o ambiente vigente), comentar no(s) card(s) e mover para **Concluído**.
6. Atualizar documentação no git e cópia no Dropbox.


---

## 6. Design patterns e arquitetura

Padrão bom é o que resolve um problema real sem virar burocracia. Na MabGeek, a regra é: **camadas claras + padrões conhecidos + SOLID**, na medida do tamanho do projeto. Sophia é um bot + painel — não precisa de microserviços, precisa de organização.

### 6.1 SOLID na prática

| Princípio | Como aparece no nosso código |
|---|---|
| **S** — Single Responsibility | Uma classe/módulo, um motivo para mudar. `EmbedBuilder` monta; `WebhookSender` envia; nenhum dos dois faz as duas coisas. |
| **O** — Open/Closed | Novo tipo de aviso da equipe entra como nova estratégia/classe, sem editar o código que já funciona. |
| **L** — Liskov Substitution | Subclasse/implementação substitui a interface sem quebrar quem usa (ex.: qualquer `NotificationChannel` pode ser usado onde um é esperado). |
| **I** — Interface Segregation | Interfaces pequenas e específicas; ninguém é obrigado a implementar método que não usa. |
| **D** — Dependency Inversion | Camada de aplicação depende de **interfaces** (Protocol/ABC no Python, `interface` no TS), não de implementação concreta (Discord, Trello, banco). |

### 6.2 Camadas (versão enxuta para Python + TypeScript)

```text
interface/       → entrada/saída: comandos do bot, rotas HTTP, telas do painel
application/     → casos de uso e serviços: orquestram o fluxo
domain/          → regras e entidades puras: sem Discord, sem Trello, sem banco
infrastructure/  → mundo externo: Discord API, Trello API, Dropbox, banco, arquivos
```

Regras de dependência:

- `domain` não importa nada das outras camadas.
- `application` importa `domain` e **interfaces** de `infrastructure`.
- `interface` chama `application`; nunca acessa banco/API direto.
- `infrastructure` implementa as interfaces e traduz o mundo externo para o domínio (via Adapter + DTO).

### 6.3 Padrões recomendados — quando usar, com exemplo na Sophia

| Padrão | Quando usar | Exemplo na Sophia |
|---|---|---|
| **Repository** | Isolar acesso a dados atrás de uma interface. | `CardRepository` com `list_open_cards()`; implementação `TrelloCardRepository` fala com a API do Trello. Trocar a fonte não muda o caso de uso. |
| **Service / Use Case** | Um fluxo de negócio completo, nomeado como ação. | `PublishEmbedUseCase`: valida o embed, monta o payload e envia pelo webhook. O comando do bot e o Painel Web chamam o **mesmo** caso de uso. |
| **Factory** | Criar objetos cuja montagem varia ou é complexa. | `EmbedFactory.from_template("announcement", data)` gera embeds padronizados da MabGeek (cor, rodapé, identidade) sem repetir código. |
| **Strategy** | Algoritmo/comportamento intercambiável. | `NotificationStrategy`: avisar no Discord, no Trello ou por e-mail — o serviço escolhe a estratégia sem `if` gigante. |
| **Observer / Event** | Reagir a acontecimentos sem acoplar quem emite e quem ouve. | Evento `CardMovedToDone` dispara aviso no canal da equipe e registro no log; quem move o card não conhece os ouvintes. |
| **Adapter** | Traduzir API externa para o nosso modelo. | `DiscordWebhookAdapter` converte nosso `Embed` (domínio) para o JSON que o Discord espera — e traduz erros HTTP para erros do domínio. |
| **DTO** (Data Transfer Object) | Transportar dados entre camadas/fronteiras sem vazar entidade interna. | `CreateEmbedRequest` (entrada do painel) e `EmbedPayloadDTO` (saída para o webhook), validados na borda. |
| **Dependency Injection** | Receber dependências prontas em vez de criá-las dentro da classe. | `PublishEmbedUseCase(sender: WebhookSender, repository: CardRepository)` — em teste, injeta-se um sender falso; em produção, o real. |
| **Singleton** ⚠️ | **Com cautela:** só para recurso único e sem estado mutável relevante (ex.: config carregada uma vez). | `Settings` lida do `.env` uma única vez. Evitar singleton para serviço com estado — vira variável global disfarçada e atrapalha teste. Preferir DI com instância única criada na composição da aplicação. |

Exemplo curto (Python, ilustrativo):

```python
# domain/embeds.py — regra pura, sem Discord
@dataclass
class Embed:
    title: str
    description: str = ""
    color: int = 0x7C5CFF

    def validate(self) -> None:
        if len(self.title) > 256:
            raise ValueError("Embed title exceeds 256 characters")

# application/publish_embed.py — caso de uso com DI
class PublishEmbedUseCase:
    def __init__(self, sender: WebhookSender) -> None:  # interface, não implementação
        self._sender = sender

    def execute(self, embed: Embed, webhook_url: str) -> None:
        embed.validate()
        self._sender.send(webhook_url, embed)  # Adapter traduz para o Discord
```

### 6.4 Anti-padrões a evitar

- **God class / módulo faz-tudo:** arquivo de 2.000 linhas que comanda o bot, acessa o Trello e formata mensagem. Quebrar por responsabilidade.
- **Lógica de negócio na interface:** regra dentro do comando do Discord ou do componente React — impossível reutilizar e testar.
- **Acesso direto ao externo espalhado:** `requests.post(discord_url)` em dez lugares. Centralizar em Adapter/Repository.
- **Estado global mutável:** dicionário global que todo mundo altera. Preferir instâncias injetadas.
- **Abstração prematura:** interface/factory para algo que só tem uma implementação e nenhuma variação prevista. Padrão entra quando a dor aparece — não antes.
- **Copiar código sem licença:** referência de produto pode inspirar, código de terceiros só com licença compatível e crédito registrado (caso do gerador de embeds: construir do zero).
- **Segredo no código:** token “temporário” commitado é token vazado. Ver seção 7.4.

### 6.5 Estrutura de pastas sugerida

**Back-end Python (Sophia):**

```text
sophia/
├── pyproject.toml
├── README.md
├── CHANGELOG.md
├── .env.example          # modelo sem segredos reais
├── src/
│   └── sophia/
│       ├── domain/           # entidades e regras puras
│       ├── application/      # casos de uso e serviços
│       ├── infrastructure/   # Discord, Trello, Dropbox, banco (adapters/repositories)
│       └── interface/        # bot (comandos), API HTTP do painel
└── tests/
    ├── unit/
    └── integration/
```

**Front-end TypeScript (Painel Web):**

```text
panel/
├── package.json
├── tsconfig.json         # strict: true
├── src/
│   ├── domain/           # tipos e regras do cliente
│   ├── application/      # hooks/serviços de caso de uso
│   ├── infrastructure/   # cliente HTTP da API, storage
│   └── interface/        # componentes e páginas (UI)
└── tests/
```

Nomes de pastas/arquivos/classes/funções em **inglês** (nomenclatura internacional); textos de tela e documentação em pt-BR.


---

## 7. Qualidade

### 7.1 Testes

- **Python:** `pytest`. **TypeScript:** `vitest` (ou o runner já adotado no projeto, mantendo um só).
- Testar primeiro o **domínio e os casos de uso** (regras, validações, payload) — é onde o erro custa caro e o teste é barato.
- Integração com Discord/Trello: testar com dublês (fake/mock) via injeção de dependência; teste contra API real só em ambiente controlado, nunca com token de produção.
- Bug corrigido ganha teste que reproduz o bug. Funcionalidade nova sem teste precisa de justificativa no PR.
- Meta inicial pragmática: cobertura das regras críticas, não número bonito. Qualidade > porcentagem.

### 7.2 Lint e formatação

| Stack | Ferramentas | Regra |
|---|---|---|
| Python | `ruff` (lint) + `black` (formato) — ou `ruff format` | Rodar antes do commit; CI reprova se estiver fora do padrão. |
| TypeScript | `eslint` + `prettier` | Idem. Configuração versionada no repo, igual para todos. |

Formatação não se discute em review: quem decide é a ferramenta.

### 7.3 Tipagem

- **Python:** type hints nas funções públicas + `mypy` (começar no modo padrão e apertar aos poucos).
- **TypeScript:** `strict: true` no `tsconfig.json`; evitar `any` — quando inevitável, comentar o porquê.
- DTOs validados na borda (ex.: `pydantic` no Python, `zod` no TypeScript, ou equivalente já adotado).

### 7.4 Segredos e segurança

- **Nunca commitar** token do bot, URL de webhook, chave de API, senha ou `.env` real. Nem em branch temporária, nem “só para testar”.
- `.env.example` versionado com nomes das variáveis e valores fictícios; `.env` real só na máquina/servidor e no **cofre seguro**.
- Vazou? Tratar como comprometido: **rotacionar/revogar imediatamente**, registrar card em **Bloqueados**/segurança e avisar o Sr. Cléo. Apagar o commit não desvaza segredo.
- Permissões mínimas: bot e integrações só com o acesso necessário.
- Dependências: atualizar com critério, revisar alertas de vulnerabilidade, não instalar pacote desconhecido sem checar origem/licença.

### 7.5 CI mínimo

Pipeline em todo PR para `develop`/`main`:

1. Lint + formato (ruff/black, eslint/prettier).
2. Tipagem (mypy, `tsc --noEmit`).
3. Testes (pytest, vitest).
4. (Quando houver) build do painel/back-end.

CI vermelho = PR não mergeia. Sem exceção “só dessa vez” — se o CI está errado, corrige-se o CI em card próprio.

---

## 8. Integração com o Trello

O board **“MAB GEEK — Desenvolvimento”** é a fonte da verdade do trabalho; o GitHub é a fonte da verdade do código. Os dois se referenciam o tempo todo.

### 8.1 Card ↔ branch ↔ PR

- **1 card = 1 branch** (nome com o número do card) = **1 PR principal** (ou poucos PRs sequenciais referenciando o mesmo card).
- Commits referenciam o card (`Refs: Trello #17`); PR linka o card; card recebe comentário com o link do PR.
- Card sem branch/PR por muito tempo em **Fazendo** é sinal de impedimento — comentar ou mover para **Bloqueados**.

### 8.2 Movendo o card conforme o estado

| Momento | Lista | Ação no card |
|---|---|---|
| Ideia/demanda registrada | **Backlog** | Descrever objetivo e critério de aceite, se já souber. |
| Priorizado para a sprint | **A fazer (sprint)** | Responsável definido. |
| Branch criada / desenvolvimento começou | **Fazendo** | Comentar branch e plano curto. |
| PR aberto aguardando revisão | **Revisão** | Comentar link do PR. |
| PR aprovado, merge feito (e release, se aplicável) | **Concluído** | Comentar o que foi entregue + versão/tag, se houver. |
| Impedimento (acesso, decisão, segredo, dependência externa) | **Bloqueados** | Comentar motivo, o que falta e de quem depende. Ao destravar, voltar para a lista anterior. |

### 8.3 Regras da casa no board

- **Tudo que Muse fizer ganha cartão** — inclusive automações, estudos e correções rápidas.
- Avanço relevante vira comentário no card (não só conversa no chat).
- Decisão tomada fora do board (chat, e-mail, reunião) é registrada no card correspondente.
- Card concluído conta a história completa: problema → solução → PR → versão.

---

## 9. Checklist rápido do desenvolvedor

### 9.1 Do card ao merge

- [ ] Card existe, está em **A fazer (sprint)** e é meu.
- [ ] `git checkout develop && git pull`
- [ ] Branch criada: `feature/<card>-<slug>` (ou `bugfix/…`, `hotfix/…`).
- [ ] Card movido para **Fazendo** + comentário com a branch.
- [ ] Código nas camadas certas, padrões aplicados sem exagero, nomes em inglês.
- [ ] Testes escritos/atualizados e passando localmente.
- [ ] Lint, formato e tipagem limpos.
- [ ] Nenhum segredo no diff; `.env` fora do commit.
- [ ] Commits atômicos em Conventional Commits, com `Refs: Trello #<card>`.
- [ ] PR aberto para o destino certo (`develop` ou `main`), checklist preenchido, print se tiver tela.
- [ ] Card movido para **Revisão** + link do PR comentado.
- [ ] Revisão respondida; CI verde; aprovação obtida.
- [ ] Merge feito (squash na feature), branch apagada.
- [ ] Patch notes + CHANGELOG preenchidos na mesma entrega; card em **Concluído** com resumo da entrega.
- [ ] Travou em algum ponto? Card em **Bloqueados** com o motivo — sem esperar em silêncio.

### 9.2 Tabela-resumo

| Situação | Branch | Sai de | PR para | Commit típico |
|---|---|---|---|---|
| Funcionalidade nova | `feature/17-embed-generator` | `develop` | `develop` | `feat(embeds): ...` |
| Bug fora de produção | `bugfix/31-webhook-timeout` | `develop` | `develop` | `fix(embeds): ...` |
| Fechar versão | `release/0.8.0` | `develop` | `main` + `develop` | `chore(release): bump version to 0.8.0` |
| Urgência em produção | `hotfix/42-token-rotation` | `main` | `main` + `develop` | `fix(security): ...` |
| Só documentação | `feature/24-onboarding-docs` | `develop` | `develop` | `docs(readme): ...` |

---

## 10. Decisões para o Sr. Cléo aprovar

Pontos que esta proposta assume, mas que precisam de validação explícita para virarem padrão oficial da MabGeek:

1. **Modelo de branches:** confirmar Git Flow clássico (`main` + `develop` + `feature/bugfix/release/hotfix`) como padrão, em vez de GitHub Flow/trunk-based.
2. **Branch principal:** `main` como branch de produção (e não `master`), com proteção ativada no GitHub.
3. **Estratégia de merge:** squash em `feature/*`/`bugfix/*` → `develop`; merge commit em `release/*`/`hotfix/*` → `main`/`develop`. Alternativa: merge commit em tudo.
4. **Quem aprova PR:** Sr. Cléo como aprovador padrão; definir se Dooko/Muse podem aprovar PRs um do outro em mudanças de baixo risco (docs, testes) e quem é o substituto na ausência do Sr. Cléo.
5. **Repositório oficial da Sophia:** confirmar qual repo é a fonte da verdade para desenvolvimento (`cleonascimento/mabgeek-sophia`, privado, citado no card do gerador de embeds; ou `mabgeek/sophia-assistente-mabgeek`, citado no onboarding) e liberar acessos/instalação do aplicativo conforme o caso.
6. **Versionamento:** SemVer + tags `vX.Y.Z` + CHANGELOG no formato Keep a Changelog; confirmar quem decide o número da próxima versão.
7. **Ferramentas de qualidade:** `ruff`/`black`/`mypy`/`pytest` no Python e `eslint`/`prettier`/`tsc strict`/`vitest` no TypeScript, com CI obrigatório em PR.
8. **Arquitetura:** camadas `domain/application/infrastructure/interface` e padrões listados na seção 6 como referência oficial, incluindo a cautela com Singleton.
9. **Documentação:** manter README/CHANGELOG/DAS no git com cópia no Dropbox; definir quem atualiza o Dropbox e em que momento do fluxo (merge ou release).
10. **Ambiente de produção:** enquanto a Sophia roda no ambiente atual, definir o processo de publicação a partir da `main`/tag — e, na migração para VM/AWS, se o deploy passa a ser automatizado a partir da tag.

---

*Proposta preparada para registro no card “Definir padrões da Fábrica de Software (Python + TypeScript)” e revisão do Sr. Cléo Gomes. Após aprovação, este documento passa a ser a referência oficial de desenvolvimento da MabGeek e deve ser versionado no repositório (com cópia no Dropbox).*
