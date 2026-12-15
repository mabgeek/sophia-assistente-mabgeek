# Sophia — Assistente MabGeek

Assistente da **MabGeek** no Discord (Projeto 001), desenvolvida pela Divisão
de Desenvolvimento de Sistemas. Hoje a Sophia é um cliente **somente leitura**
da API do Discord: lista servidores e canais, lê mensagens recentes e baixa
anexos dos canais da equipe — para recuperar roteiros, pautas e arquivos e
organizá-los (primeiro uso: roteiros e pautas da edição 2 do *Mab no Radar*).
Ao lado dela vive o **gerador de embeds via webhooks**, ferramenta interna
para montar e publicar mensagens ricas no Discord.

> **Repositório oficial:** `mabgeek/sophia-assistente-mabgeek` — é aqui que o
> desenvolvimento acontece. **Board:** “MAB GEEK — Desenvolvimento” no Trello.

## Stack

| Camada | Tecnologia |
|---|---|
| Back-end | **Python 3.12** (somente biblioteca padrão no cliente Discord) |
| Front-end | **TypeScript** (tipos e formatação da saída JSON) |
| Formato de dados | **JSON** (saída da CLI e payloads do Discord) |
| Ferramenta web | HTML autocontido, sem dependências e sem build |

## Estrutura do repositório

```text
.
├── README.md                  # este arquivo
├── CHANGELOG.md               # histórico de versões (Keep a Changelog)
├── GIT-FLOW.md                # modelo de branches aprovado
├── pyproject.toml             # projeto Python e dependências de dev
├── docs/                      # documentação da equipe (comece por docs/README.md)
│   ├── getting-started.md     # setup e primeiros comandos
│   ├── architecture.md        # como a Sophia é organizada
│   ├── contributing.md        # como contribuir (Git Flow, PR, Trello)
│   ├── development-standard.md# padrão completo aprovado (Git Flow + design patterns)
│   ├── embed-generator.md     # gerador de embeds e button roles
│   └── operations.md          # operação, token, segurança, troubleshooting
├── src/mabgeek_discord/       # cliente REST do Discord (v10) + CLI
├── frontend/                  # TypeScript: tipos e formatação da saída JSON
├── tests/                     # testes Python (transporte falso, sem rede)
└── embed-generator/           # gerador de embeds (fases 1 e 2) + bot/button_roles.py
```

## Como começar em 5 minutos

```bash
git clone https://github.com/mabgeek/sophia-assistente-mabgeek.git
cd sophia-assistente-mabgeek
git checkout develop

python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

export DISCORD_BOT_TOKEN="<token do cofre seguro>"   # nunca commitar
python -m mabgeek_discord guilds                     # lista os servidores
```

Testes (sem rede e sem token real):

```bash
python -m pytest        # ou: python3 -m unittest discover -s tests
```

Guia completo, incluindo o front-end TypeScript: **[docs/getting-started.md](docs/getting-started.md)**.

## Documentação

O índice com trilhas por perfil (novo dev, revisor, operação) está em
**[docs/README.md](docs/README.md)**. Atalhos:

- [Primeiros passos](docs/getting-started.md) · [Arquitetura](docs/architecture.md)
- [Como contribuir](docs/contributing.md) · [Git Flow](GIT-FLOW.md) ·
  [Padrão de desenvolvimento](docs/development-standard.md)
- [Gerador de embeds](docs/embed-generator.md) · [Operação](docs/operations.md)
- [Painel de administração](docs/admin-panel.md) · [Sophia em qualquer servidor](docs/multi-server.md)

## Git Flow (resumo)

- `main` = produção estável/protegida; `develop` = integração da sprint.
  **Nada de commit direto** nas duas: tudo entra via pull request revisado e
  aprovado pelo Sr. Cléo.
- Trabalho novo sai da `develop` em `feature/<cartao>-<descricao>` (número do
  card do Trello) e volta por PR para a `develop`. Correções urgentes usam
  `hotfix/*` a partir da `main`; fechamento de versão usa `release/<versao>`
  com tag SemVer.
- Commits em **Conventional Commits**, código em inglês, documentação em pt-BR.

Detalhes: [GIT-FLOW.md](GIT-FLOW.md) e [docs/contributing.md](docs/contributing.md).

## Segurança do token

- O token do bot é lido **somente** da variável de ambiente
  `DISCORD_BOT_TOKEN`. Ele nunca fica em código, arquivo versionado, card,
  print ou chat — guarde no cofre seguro e exporte só no ambiente de execução.
- URL de webhook também é segredo: quem tem a URL publica no canal.
- Vazou qualquer segredo? Trate como comprometido: rotacione/revogue na hora,
  registre card em **Bloqueados** e avise o Sr. Cléo. Veja
  [docs/operations.md](docs/operations.md).

## Estado atual e próximos passos

- ✅ Cliente Discord somente leitura (CLI em JSON) e front-end TypeScript de tipos.
- ✅ Gerador de embeds fases 1 e 2 (builder, preview, webhook, botões/menus,
  button roles) — aguardando teste com webhook/bot reais.
- 🔜 Planejado: mensagens agendadas, Components V2 e templates (fase 3);
  editor visual no Painel Web e slash commands (fase 4).
