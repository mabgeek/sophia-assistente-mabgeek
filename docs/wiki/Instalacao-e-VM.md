# Instalação e VM

## Caminho rápido (desenvolvedor)

Setup, variável de ambiente e primeiros comandos da CLI:
[Primeiros passos](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/getting-started.md).

Lembrete: o pacote fica em `src/`, então rodando sem instalar é preciso
`PYTHONPATH=src` (ex.: `PYTHONPATH=src python3 -m mabgeek_discord --help`).
O token vem **só** da variável `DISCORD_BOT_TOKEN`.

## VM completa (ambiente do Sr. Cléo)

Passo a passo do VirtualBox vazio até bot online e painel aberto —
rede/NAT, SSH, Developer Portal, intents, troubleshooting:
[Guia completo da VM](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/vm-guide.md).

Pontos que mais pegam:

- Bot e painel são **processos separados**; fechar o terminal para os
  dois (até Docker/systemd assumirem — veja [CI/CD e Docker](CI-CD-e-Docker.md)).
- Variáveis de ambiente **não sobrevivem** a reinício da VM/processo.
- Intents privilegiadas precisam estar ligadas no Developer Portal:
  **Message Content** e **Server Members** (esta última com fallback: sem
  ela o bot sobe sem eventos de membros e avisa no log).
- Redirect do painel precisa estar cadastrado no portal
  (`http://localhost:8000/auth/discord/callback` no ambiente local;
  produção pede HTTPS e redirect correspondente).

## Bot online e multi-servidor

- [Bot online (Gateway)](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/bot-online.md) — presença, comandos,
  button roles, systemd.
- [Sophia em qualquer servidor](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/multi-server.md) — bot público,
  convite OAuth2 com permissões mínimas, config por servidor.
  Se o convite bloquear, confira no portal: **Public Bot** ligado e
  **“Requer concessão de código OAuth2”** desligado.
- [Operação](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/operations.md) — token e rotação, segurança,
  troubleshooting.
