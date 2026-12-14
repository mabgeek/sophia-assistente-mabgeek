# BUILD — Sophia — Assistente MabGeek

Descrição completa do build, conforme pedido do Sr. Cléo no Slack
(#sophia-assistente-mabgeek) em 14/12/2026.

## Identificação

| Item | Valor |
|---|---|
| Nome do projeto | Sophia — Assistente MabGeek |
| Versão da baseline | `develop` (MVP aprovado pelo Sr. Cléo em 14/12/2026) |
| Versão da build | **v0.8.0** |
| Data da build | 14/12/2026 |
| Commit da `develop` | `99abd1bd807793c30fa9d3b145041cf5b79e104e` |
| Repositório oficial | `mabgeek/sophia-assistente-mabgeek` |
| Pacote | `sophia-build-v0.8.0.zip` |
| Responsável técnico | Dohko — Tech Leader (code review, padrão do código-fonte, aprovação de PRs) |
| Gerente de Projetos | Nones Bezerra |
| Aprovação de produto | Sr. Cléo |

> Observação de versionamento: a versão que rodava na máquina do Sr. Cléo
> foi considerada obsoleta. Esta build fecha a nova baseline do MVP como
> v0.8.0. O código importado para o repositório oficial era o pacote
> v0.1.0 (somente leitura); a numeração v0.8.0 sucede a v0.7.0 citada no
> onboarding da equipe.

## Conteúdo do pacote

- `src/mabgeek_discord/` — back-end Python (cliente somente leitura da API
  REST oficial do Discord v10 + CLI), somente biblioteca padrão.
- `frontend/` — front-end TypeScript (tipos espelhando a saída JSON e
  funções de formatação).
- `embed-generator/` — gerador de embeds via webhooks (fases 1 e 2):
  builder com preview ao vivo, componentes (botões e menus de seleção),
  import/export JSON, envio via webhook e módulo Python de button roles
  (`embed-generator/bot/button_roles.py`).
- `tests/` — testes do back-end (pytest, transporte falso, sem rede).
- `docs/` — documentação da equipe: primeiros passos, arquitetura, como
  contribuir, gerador de embeds, operações, padrão de desenvolvimento e
  equipe/responsabilidades.
- `README.md`, `CHANGELOG.md` (atualizado com a v0.8.0), `GIT-FLOW.md`,
  `pyproject.toml` e este `BUILD.md`.

**Nenhum segredo vai no pacote**: sem token, sem URL de webhook, sem `.env`.

## Requisitos

- Python 3.12 ou superior (back-end e button roles).
- Node.js (apenas para compilar o front-end TypeScript e rodar o teste de
  payload do gerador de embeds).
- Conta/bot do Discord da MabGeek com permissões somente leitura
  (View Channel + Read Message History) para o MVP.

## Instalação

1. Extraia o zip em uma pasta nova, por exemplo `C:\MabGeek\Sophia-v0.8.0`
   (Windows) ou `~/sophia-v0.8.0` (Linux/macOS).
2. Back-end: não há dependências de runtime (só biblioteca padrão).
   Para rodar os testes, instale o pytest em um ambiente virtual:
   `python -m venv .venv` e depois `pip install pytest` dentro dele.
3. Front-end (opcional): dentro de `frontend/`, rode `npm install` e
   `npm run build` (confira os scripts em `frontend/package.json`).

## Configuração

O token do bot é lido **somente** da variável de ambiente
`DISCORD_BOT_TOKEN`. Nunca coloque o token em código, arquivo, card ou chat.

- Windows (PowerShell, sessão atual):
  `$env:DISCORD_BOT_TOKEN = "<token>"`
- Windows (permanente, usuário atual): Painel de Controle → Variáveis de
  ambiente → nova variável `DISCORD_BOT_TOKEN`.
- Linux/macOS: `export DISCORD_BOT_TOKEN="<token>"`

## Comandos de uso

Na raiz do pacote, com `src` no caminho do Python
(Windows PowerShell: `$env:PYTHONPATH = "src"`; Linux/macOS:
`PYTHONPATH=src`):

```text
python -m mabgeek_discord guilds
python -m mabgeek_discord channels <guild_id>
python -m mabgeek_discord messages <channel_id> --limit 50
python -m mabgeek_discord download <channel_id> <pasta_destino> --limit 50
```

Gerador de embeds: abra `embed-generator/index.html` no navegador, monte o
embed, confira o preview e envie pela URL de webhook do canal (a URL nunca
é salva pela ferramenta). Botões de link funcionam via webhook; botões e
menus interativos exigem o bot/Gateway (button roles).

## Testes executados nesta build (14/12/2026)

| Suíte | Comando | Resultado |
|---|---|---|
| Payload do gerador (fases 1 e 2) | `node embed-generator/tests/test-payload.mjs` | ✅ Todos os testes passaram |
| Button roles (Python) | `python -m unittest discover -s embed-generator/bot/tests` | ✅ 12 testes, OK |
| Back-end (pytest) | `PYTHONPATH=src python -m pytest tests -q` | ✅ 9 passed |

Observações honestas: os testes usam transporte falso (sem rede e sem token
real). Ainda **não** foi feito teste real com webhook/bot do Discord; essa é
a próxima etapa registrada no Trello.

## Changelog resumido (v0.8.0)

- Novo build completo com descrição da build (`BUILD.md`).
- Gerador de embeds via webhooks, fases 1 e 2, com button roles.
- Documentação estruturada da equipe, `GIT-FLOW.md` e padrão de
  desenvolvimento (Git Flow + design patterns) aprovado.
- Dohko registrado como Tech Leader/aprovador de PRs.
- Versão do projeto atualizada para 0.8.0 (nova baseline do MVP).

Detalhes em `CHANGELOG.md`.

## Substituir a versão obsoleta (máquina do Sr. Cléo — Windows)

1. Pare a Sophia antiga (feche o processo/janela que estiver rodando).
2. Faça backup da pasta antiga (renomeie para `Sophia-antiga-backup`),
   sem apagar nada ainda.
3. Extraia `sophia-build-v0.8.0.zip` em uma pasta nova
   (ex.: `C:\MabGeek\Sophia-v0.8.0`).
4. Configure `DISCORD_BOT_TOKEN` como variável de ambiente (seção
   Configuração). Se o token antigo foi o que vazou/rotacionou, use
   somente o token novo gerado.
5. Teste rápido: abra o PowerShell na pasta nova,
   `$env:PYTHONPATH = "src"` e rode
   `python -m mabgeek_discord guilds`. Deve listar os servidores do bot.
6. Abra `embed-generator/index.html` e confira o gerador de embeds.
7. Com tudo funcionando por alguns dias, a pasta antiga pode ser arquivada
   no Dropbox e removida da máquina.

## Próximos passos (pós-MVP, nesta ordem)

1. Teste real com webhook/bot e button roles com Gateway.
2. Mensagens agendadas e templates.
3. Painel web.
