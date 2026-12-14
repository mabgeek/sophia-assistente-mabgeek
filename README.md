# Sophia — Assistente Mab Geek

Assistente **somente leitura** da Mab Geek no Discord (Projeto 001): lista servidores/canais, lê mensagens
recentes e baixa anexos dos canais da equipe, para recuperar roteiros, pautas
e arquivos e organizá-los no Dropbox. Primeiro uso: roteiros e pautas da
edição 2 do Mab no Radar.

Stack oficial da Fábrica de Software: **Python** no back-end, **TypeScript**
no front-end, **JSON** como formato de saída/documentos.

## Estrutura

- `src/mabgeek_discord/` — cliente da API REST oficial do Discord (v10) + CLI.
  Somente biblioteca padrão do Python 3.12 (sem dependências de runtime).
- `tests/` — pytest com transporte falso (sem rede, sem token real).
- `frontend/` — tipos TypeScript espelhando a saída JSON e funções de formatação.

## Setup

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Variável de ambiente (segredo)

O token do bot é lido **somente** de `DISCORD_BOT_TOKEN`. Ele nunca fica em
código, arquivo ou chat: guarde no cofre seguro e exporte só no ambiente de
execução.

```bash
export DISCORD_BOT_TOKEN="..."   # valor vindo do cofre seguro
```

## Uso (saída em JSON)

```bash
python -m mabgeek_discord guilds
python -m mabgeek_discord channels <guild_id>
python -m mabgeek_discord messages <channel_id> --limit 50
python -m mabgeek_discord download <channel_id> ./downloads --limit 50
```

## Permissões mínimas do bot

Ao convidar o bot para o servidor da Mab Geek, conceda apenas:
**View Channel** e **Read Message History** nos canais da equipe.
Nada de enviar/apagar mensagens, administrar canais ou membros.
O bot deve ser criado com a **conta oficial do Discord da Mab Geek**,
nunca com conta pessoal.

## Testes, lint e CI

```bash
ruff check .
pytest -q
cd frontend && npm ci && npm run build
```

A esteira em `../.github/workflows/ci.yml` roda lint + testes do back-end e
o build do front-end a cada push/pull request.

## Versionamento

Versão atual: **0.1.0** (versionamento semântico MAJOR.MINOR.PATCH, mantida
em sincronia em `pyproject.toml`, `src/mabgeek_discord/__init__.py` e
`frontend/package.json`). Histórico completo em [CHANGELOG.md](CHANGELOG.md).
Todo o código-fonte é comentado em português.
