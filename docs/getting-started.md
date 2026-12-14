# Primeiros passos

Guia para sair do zero e rodar a Sophia localmente. Tempo estimado: 10 minutos.

## Pré-requisitos

- **Python 3.12** e **git**
- **Node.js** (para o front-end TypeScript e para os testes do gerador de embeds)
- Acesso ao repositório `mabgeek/sophia-assistente-mabgeek` e ao board
  “MAB GEEK — Desenvolvimento” no Trello
- Token do bot **apenas** se for consultar o Discord de verdade — para rodar
  os testes, não precisa de token nenhum

## 1. Clonar e entrar na branch de integração

```bash
git clone https://github.com/mabgeek/sophia-assistente-mabgeek.git
cd sophia-assistente-mabgeek
git checkout develop
```

O trabalho do dia a dia sai da `develop` (ver [contributing.md](contributing.md)).

## 2. Setup do back-end Python

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

O cliente Discord usa **somente a biblioteca padrão** do Python em runtime;
o extra `[dev]` traz as ferramentas de teste.

## 3. Variável de ambiente do token

O token do bot é lido **somente** de `DISCORD_BOT_TOKEN`:

```bash
export DISCORD_BOT_TOKEN="<cole o token do cofre seguro>"
```

Regras de segurança (sem exceção):

- Nunca commitar o token, nem em branch temporária, nem “só para testar”.
- Nunca colar o token em card do Trello, chat, print ou documento.
- `.env` local, se usar, fica fora do git (o `.gitignore` já protege).
- Sem token válido, a CLI não consulta o Discord — mas os testes rodam
  normalmente, porque usam transporte falso.

## 4. Primeiros comandos da CLI

A saída é sempre **JSON**:

```bash
python -m mabgeek_discord guilds                    # servidores do bot
python -m mabgeek_discord channels <guild_id>       # canais de um servidor
python -m mabgeek_discord messages <channel_id> --limit 50
```

A Sophia é **somente leitura**: ela lista, lê e baixa anexos; não publica nem
apaga nada nos canais por essa CLI.

## 5. Rodar os testes

```bash
python -m pytest                                     # suíte Python
node embed-generator/tests/test-payload.mjs          # payload do gerador
python3 -m unittest discover -s embed-generator/bot/tests -v   # button roles
```

Nenhum teste precisa de rede ou de token real.

## 6. Front-end TypeScript

A pasta `frontend/` contém os tipos TypeScript que espelham a saída JSON da
CLI e funções de formatação:

```bash
cd frontend
npm install
npx tsc --noEmit     # checagem de tipos
```

## 7. Gerador de embeds (sem setup)

É um HTML autocontido: abra `embed-generator/index.html` no navegador ou sirva
a pasta com `python3 -m http.server 8000`. Guia prático em
[embed-generator.md](embed-generator.md).

## Problemas comuns no setup

| Sintoma | Causa provável | Correção |
|---|---|---|
| `ModuleNotFoundError: mabgeek_discord` | venv inativo ou pacote não instalado | Ativar `.venv` e rodar `pip install -e ".[dev]"` |
| Erro de autenticação na CLI | `DISCORD_BOT_TOKEN` ausente/inválido | Exportar o token atual do cofre seguro |
| `tsc` não encontrado | Dependências do front não instaladas | `cd frontend && npm install` |

Mais situações de operação em [operations.md](operations.md).
