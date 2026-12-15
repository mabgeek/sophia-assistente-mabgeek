# Entrada/saída de membros — boas-vindas e despedida

Quando um membro **entra** ou **sai** de um servidor, a Sophia posta um
embed no canal que o administrador definiu para aquele evento. Cada embed
tem seu próprio canal, texto, cor e imagem — tudo configurado por servidor
na GUI do [painel de administração](admin-panel.md), sem mexer em código.

## Como funciona

1. O bot escuta os eventos do Gateway `on_member_join` / `on_member_remove`
   (intent privilegiada de membros, ver abaixo).
2. A decisão é pura e testável (`bot/member_events.py`): a partir da
   configuração do servidor, monta o embed ou fica em silêncio.
3. Silêncio quando: o toggle daquele embed está desligado, nenhum canal de
   destino foi definido, ou o evento é de um bot (evita loop/spam,
   inclusive a própria Sophia entrando no servidor).
4. A configuração é relida a cada evento do backend de persistência
   compartilhado painel ↔ bot ([banco de dados](database.md)): salvar no
   painel vale já para o bot online, sem reiniciar.

## Pré-requisito: Server Members Intent

Eventos de membros exigem a intent privilegiada **Server Members**:

1. [Discord Developer Portal](https://discord.com/developers/applications)
   → aplicação **Sophia** → **Bot** → **Privileged Gateway Intents**.
2. Ligue **Server Members Intent** e salve.
3. Reinicie o bot.

Se a intent estiver desligada no portal, o Discord recusa a conexão com
essa intent — a Sophia **sobe mesmo assim**, sem os eventos de membros, e
registra um aviso no log explicando o passo acima (fallback automático).
Para nem pedir a intent, defina `SOPHIA_BOT_MEMBERS=0` no ambiente do bot
(padrão `1`).

A Sophia também precisa, nos canais escolhidos, das permissões **Ver
canal**, **Enviar mensagens** e **Inserir links** (embeds). Sem permissão,
o evento é registrado no log e nada quebra.

## Configurar no painel

Painel → servidor → seção **Boas-vindas e despedida**:

| Campo | Para quê |
|---|---|
| Embed ligado (toggle) | Liga/desliga boas-vindas e despedida, separados |
| Canal do embed | **Em qual canal cada embed vai** (seletor de canais de texto/anúncios; “nenhum canal” = não postar) |
| Título / Descrição | Texto do embed, com variáveis (abaixo) |
| Cor | Seletor de cor do embed |
| Imagem (URL opcional) | Imagem grande do embed (`https://...`) |

A foto do membro entra como miniatura (thumbnail) automaticamente.

### Variáveis nos textos

| Variável | Vira |
|---|---|
| `{usuario}` | Menção ao membro (`<@id>`) |
| `{nome}` | Nome de exibição do membro |
| `{servidor}` | Nome do servidor |
| `{membros}` | Total de membros do servidor (quando conhecido) |

Padrões: boas-vindas verde “Bem-vindo(a), {usuario}! 👋” e despedida
vermelha “Até logo, {usuario} 👋” — desligados e sem canal até o
administrador configurar (nada de spam em servidor alheio).

## API

Os campos fazem parte da configuração por servidor
(`PUT /api/guilds/<guild_id>/config`, sessão + CSRF + admin):
`welcome_enabled`, `welcome_channel_id`, `welcome_title`,
`welcome_description`, `welcome_color`, `welcome_image_url` e os
equivalentes `farewell_*`. Canal como ID em texto ou `null`; cor como
inteiro ou `"#RRGGBB"`. Detalhes em [api.md](api.md) e
[openapi.yaml](openapi.yaml).
