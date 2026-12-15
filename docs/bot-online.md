# Bot online da Sophia (Gateway)

Processo persistente que mantém a Sophia **online** no Discord: conecta no
Gateway, mostra presença, responde a comandos/menções e trata botões de
cargo (button roles). É a etapa pós-MVP: o MVP somente leitura (`sync`)
continua existindo como CLI sob demanda e não fica online.

## Decisão de arquitetura: discord.py como dependência opcional

A stdlib do Python não tem cliente WebSocket, e o Gateway exige heartbeat,
reconexão com *resume* e tratamento de intents. Reimplementar isso à mão
seria frágil; `discord.py` é o padrão de mercado e já resolve tudo isso.

Para não pesar o restante do projeto, ele é **opcional**:

```bash
pip install ".[bot]"   # só quem vai rodar o bot online
```

CLI, MVP e SSO continuam rodando só com a stdlib (Python 3.12+). O código
segue Ports & Adapters: `domain`/`service`/`roles` são puros e testáveis
sem rede nem token; `adapter` é a camada fina sobre o discord.py (import
preguiçoso).

## O que o bot faz hoje

- Fica **online** com presença configurável (`SOPHIA_BOT_PRESENCE`).
- `!ping` → responde “Pong!” com a latência.
- `!status` → status, nº de servidores e latência.
- `!help` / `!ajuda` → lista de comandos.
- **Menção** à Sophia → responde com a ajuda.
- **Button roles**: clique em botão com `custom_id` `sophia:role:<slug>`
  alterna o cargo associado (mesma convenção/arquivo do gerador de embeds).
- **Cargos por reação**: painéis criados no painel web; reagir dá/remove
  cargos conforme o modo. Guia: `docs/reaction-roles.md`.
- Ignora mensagens de outros bots (sem loops).

## Intents (mínimas)

| Intent | Para quê | Privilegiada? |
|---|---|---|
| `guilds` | presença e lista de servidores | não |
| `guild_messages` | receber mensagens em canais | não |
| `guild_reactions` | eventos de reação (cargos por reação) | não |
| `message_content` | ler o texto de `!ping` etc. em servidores | **sim** |

Ative a privilegiada em: **Discord Developer Portal → aplicação Sophia →
Bot → Privileged Gateway Intents → Message Content Intent → Save**.

Sem ela, defina `SOPHIA_BOT_MESSAGE_CONTENT=0`: o bot continua online,
responde a **menções**, **botões de cargo** e **cargos por reação**, mas
não lê comandos
`!ping` digitados no canal. Button roles não exigem intent privilegiada,
mas exigem permissão **Manage Roles** e o cargo da Sophia **acima** dos
cargos que ela alterna na hierarquia do servidor.

## Configuração (variáveis de ambiente)

| Variável | Obrigatória | Padrão | Descrição |
|---|---|---|---|
| `DISCORD_BOT_TOKEN` | sim | — | Token do bot. Nunca em código/arquivo do repo. |
| `SOPHIA_BOT_PREFIX` | não | `!` | Prefixo dos comandos (1–3 caracteres). |
| `SOPHIA_BOT_PRESENCE` | não | `MabGeek \| !help` | Texto da atividade/presença. |
| `SOPHIA_BOT_MESSAGE_CONTENT` | não | `1` | `0` desliga a intent privilegiada. |
| `SOPHIA_BUTTON_ROLES_FILE` | não | `button_roles.json` | Atribuições botão → cargo. |
| `SOPHIA_BUTTON_ROLE_BINDINGS` | não | — | JSON opcional de atribuições iniciais. |

## Rodar na VM Ubuntu (teste manual)

```bash
cd ~/sophia-assistente-mabgeek
git checkout develop && git pull
python3 -m venv .venv && .venv/bin/pip install ".[bot]"
read -s DISCORD_BOT_TOKEN; export DISCORD_BOT_TOKEN   # cole o token, Enter
PYTHONPATH=src .venv/bin/python -m mabgeek_discord bot --check   # valida sem conectar
PYTHONPATH=src .venv/bin/python -m mabgeek_discord bot           # sobe e fica online
```

No Discord, a Sophia passa a aparecer **online**; teste `!ping` num canal
e mencione a Sophia. `Ctrl+C` para o processo (ela volta a ficar offline).

## Rodar como serviço (systemd)

Exemplo pronto em [`deploy/sophia-bot.service`](../deploy/sophia-bot.service).
Resumo:

```bash
sudo mkdir -p /etc/sophia
sudo tee /etc/sophia/sophia.env >/dev/null <<'EOF'
DISCORD_BOT_TOKEN=cole-o-token-aqui
EOF
sudo chmod 600 /etc/sophia/sophia.env
sudo cp deploy/sophia-bot.service /etc/systemd/system/
# ajuste User/WorkingDirectory/ExecStart no arquivo, se necessário
sudo systemctl daemon-reload
sudo systemctl enable --now sophia-bot
systemctl status sophia-bot
journalctl -u sophia-bot -f
```

O token fica só em `/etc/sophia/sophia.env` (permissão `600`, fora do repo).

## Troubleshooting

- **`PrivilegedIntentsRequired` / bot não conecta**: ative a *Message
  Content Intent* no Developer Portal, ou rode com
  `SOPHIA_BOT_MESSAGE_CONTENT=0`.
- **`LoginFailure` / 401**: token errado ou resetado — gere um novo em
  Developer Portal → Sophia → Bot → Reset Token e atualize o ambiente.
- **Bot online, mas `!ping` sem resposta**: intent *Message Content*
  desligada no portal (menção e botões continuam funcionando).
- **Botão de cargo sem efeito**: falta atribuição em
  `button_roles.json`/`SOPHIA_BUTTON_ROLE_BINDINGS`, falta permissão
  *Manage Roles*, ou o cargo da Sophia está abaixo do cargo alternado.
- **`discord.py não instalado`**: rode `pip install ".[bot]"` no venv.

## Limitações atuais

- Comandos são de prefixo (`!ping`); slash commands ficam para a fase do
  painel web/embeds fase 4.
- Button roles persistem em JSON local (Repository trocável por banco no
  futuro); menus de seleção ainda não têm handler.
- Um único processo/instância (sem sharding) — suficiente para o servidor
  MabGeek; escalar é trabalho futuro.
- Sem agendamento 24h de embeds ainda (o agendamento da fase 3 é local,
  no navegador); o scheduler do bot é o próximo passo natural.
