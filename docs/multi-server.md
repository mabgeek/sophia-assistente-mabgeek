# Sophia em qualquer servidor (multi-guild)

Como fazer a Sophia entrar em **qualquer servidor do Discord** — não só no
servidor da MabGeek — e como ela se comporta em cada um: link de convite
OAuth2, permissões completas (Administrator), configuração separada por servidor e os limites
honestos dessa fase.

Pré-requisito: a Sophia **online** (processo do Gateway rodando), conforme
[bot-online.md](bot-online.md). Um bot offline pode até ser convidado, mas
não responde nada até o processo subir.

## 1. Tornar o bot público (passo manual do dono da aplicação)

Por padrão, só a conta dona da aplicação consegue adicionar o bot a
servidores. Para qualquer pessoa convidar a Sophia:

1. Abra o [Discord Developer Portal](https://discord.com/developers/applications)
   e entre com a conta dona da aplicação Sophia.
2. Selecione a aplicação **Sophia** → aba **Bot**.
3. Ligue **Public Bot** ("bot público").
4. Confirme que **Requires OAuth2 Code Grant** está **desligado** (ligado,
   ele quebra o link de convite simples).
5. Salve. Pronto — nenhum código muda; é só essa chave.

> Só o dono da aplicação (ou membros da equipe da aplicação no portal)
> consegue mexer nisso. Ninguém da equipe de desenvolvimento precisa — nem
> deve — receber o token do bot para isso.

## 2. Gerar o link de convite

O link é público e **não usa o token** — só o Client ID da aplicação
(Developer Portal → Sophia → **OAuth2 → General → Client ID**):

```bash
export DISCORD_CLIENT_ID="<client-id-da-sophia>"
PYTHONPATH=src python3 -m mabgeek_discord invite-url
```

Saída (JSON): `invite_url`, escopos, permissões pedidas e o porquê de cada
uma. Também aceita `--client-id <id>` direto. O link tem o formato:

```text
https://discord.com/oauth2/authorize?client_id=<id>&permissions=<bits>&scope=bot%20applications.commands
```

Quem abre o link escolhe o servidor (precisa ter a permissão **Gerenciar
servidor** nele), revisa as permissões pedidas e confirma. A Sophia entra
na hora e já responde `!ping`, `!status`, `!help` e menções — desde que o
processo dela esteja online (item 5).

## 3. Permissões pedidas — completas (Administrator, permitir tudo)

| Permissão | Para quê |
|---|---|
| `add_reactions` | adicionar as reações dos painéis de cargos por reação |
| `view_channel` | enxergar os canais onde a Sophia vai atuar |
| `send_messages` | responder comandos (`!ping`/`!status`/`!help`) e menções |
| `manage_messages` | remover a reação do membro nos modos `verify`/`drop` de cargos por reação |
| `embed_links` | enviar respostas e embeds formatados |
| `read_message_history` | ler o contexto recente das conversas |
| `manage_roles` | dar/remover cargos (button roles e cargos por reação) |
| `use_application_commands` | comandos de barra (slash commands, escopo `applications.commands`) |

O convite pede `Administrator` (`permissions=8`), que no Discord concede
**todas** as permissões da tabela acima e qualquer outra (canais, cargos,
moderação, voz) — decisão da Rebeca em 2026-12-18 (“PERMITIR TUDO”), para
nenhum módulo da Sophia travar por falta de permissão. Quem convida revisa
na tela oficial do Discord e pode desmarcar antes de confirmar; nesse caso,
módulos que dependem da permissão removida podem não funcionar.

Atenção à **hierarquia de cargos**: para alternar um cargo, o cargo da
Sophia precisa estar **acima** dele em Configurações do servidor → Cargos.

## 4. Intents necessárias

As mesmas do bot online (nada muda por servidor): `guilds`,
`guild_messages` e a privilegiada **Message Content** (para ler `!ping` em
servidores), ligada em Developer Portal → Sophia → Bot → **Privileged
Gateway Intents**. Sem ela (`SOPHIA_BOT_MESSAGE_CONTENT=0`), a Sophia ainda
responde a menções e botões em qualquer servidor.

## 5. Configuração separada por servidor

Cada servidor tem suas preferências, guardadas por `guild_id` no arquivo
`guild_configs.json` (variável `SOPHIA_GUILD_CONFIGS_FILE`; JSON local fora
do Git, atrás de um Repository substituível por banco depois):

```json
{
  "111111111111111111": {
    "guild_id": 111111111111111111,
    "guild_name": "Exemplo",
    "prefix": "!",
    "commands_enabled": true,
    "mention_reply_enabled": true,
    "button_roles_enabled": true,
    "welcome_enabled": false,
    "active": true
  }
}
```

Comportamento:

- **Entrou num servidor novo** (evento `guild_create`): a configuração é
  criada com padrões seguros — comandos/menções/button roles ligados,
  prefixo padrão, e **nenhuma mensagem automática de boas-vindas**
  (`welcome_enabled: false`; nada de spam em servidor alheio).
- **Prefixo é por servidor**: trocar o `prefix` de um servidor não afeta os
  outros (útil quando outro bot já usa `!`).
- **Desligar por servidor**: `commands_enabled`, `mention_reply_enabled` e
  `button_roles_enabled` valem só para aquele `guild_id`.
- **Saiu/foi removida** (`guild_delete`): a configuração é marcada
  `active: false`, **sem apagar** — se o servidor convidar a Sophia de
  volta, as preferências retornam.
- **Ao ligar**, a Sophia sincroniza a configuração de todos os servidores
  em que já está (idempotente; não sobrescreve preferências).
- DM continua funcionando com o comportamento global, sem configuração.

Editar o JSON à mão com o bot parado é o caminho atual para ajustar um
servidor; um comando/painel de configuração é trabalho futuro (painel web).

## 6. Limitações honestas

- **Hospedagem 24/7**: a Sophia só responde enquanto o processo estiver
  rodando. Hoje ela roda na VM do Sr. Cléo; se a VM desligar, ela fica
  offline em **todos** os servidores. Para uso público sério, o próximo
  passo é uma hospedagem sempre ligada (VPS/serviço systemd — exemplo em
  `deploy/sophia-bot.service`).
- **Verificação do Discord**: a partir de **100 servidores**, o Discord
  exige verificação do bot (e revisão das intents privilegiadas, como
  Message Content) para continuar crescendo. Abaixo disso, nada a fazer.
- **Sharding**: uma instância só atende bem até milhares de servidores; o
  Discord só exige sharding do Gateway acima de ~2.500 servidores. Quando
  chegar lá, troca-se o cliente por `AutoShardedClient` — o service e as
  configurações por servidor não mudam.
- **Estado local**: configurações por servidor e button roles vivem em
  JSON local (Repository). Serve para esta fase; com muitos servidores ou
  mais de uma instância, migrar para banco de dados.
- **Button roles por servidor**: as atribuições botão → cargo ainda são um
  arquivo global; o `role_id` é de um servidor específico, então botão de
  um servidor não funciona em outro (erro amigável). Separar por
  `guild_id` é evolução natural junto do painel.
- **Slash commands**: o escopo `applications.commands` já vai no convite,
  mas os comandos de barra em si ainda não foram implementados (hoje são
  comandos de prefixo e menção).

## Resumo para quem opera

1. Dono da aplicação liga **Public Bot** (uma vez).
2. `invite-url` gera o link; compartilhe onde quiser.
3. Mantenha o processo da Sophia online — é ele que atende todos os
   servidores ao mesmo tempo.
