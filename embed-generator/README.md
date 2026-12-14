# Sophia — Gerador de Embeds via Webhooks (Fases 1 e 2)

Ferramenta interna da **MabGeek** para montar embeds e **componentes**
(botões e menus de seleção) do Discord. Embeds e botões de link publicam via
webhook, **sem precisar do token do bot**; botões de ação e menus são
interativos e exigem o bot Sophia (Gateway) — o módulo Python dessa parte
fica em [`bot/`](bot/README.md) (*button roles*). Construída do zero, com
identidade MabGeek.

> ⚠️ **Não copiar código do message.style** — aquele repositório não tem
> licença. Ele serve apenas como referência de funcionalidades.

## Como abrir

É um único arquivo HTML autocontido, sem dependências e sem build:

- Abra `index.html` direto no navegador (duplo clique), ou
- Sirva a pasta com qualquer servidor estático, ex.:
  `python3 -m http.server 8000` e acesse `http://localhost:8000`.

## Como usar

1. **Mensagem** — nome/avatar do webhook e texto opcional acima do embed.
2. **Embed** — título (com URL opcional), descrição, cor (seletor + hex),
   autor, thumbnail, imagem grande, rodapé e timestamp.
3. **Campos** — adicione/remova campos dinamicamente; marque *inline* para
   exibir lado a lado (grade de até 3 por linha no Discord).
4. **Componentes** (fase 2) — monte linhas de ação com botões
   (*primary/secondary/success/danger/link*, label, emoji, `custom_id` ou URL)
   e menus de seleção *string* (placeholder, mín./máx. de escolhas, opções com
   label/value/descrição/emoji). Convenção MabGeek para cargos:
   `custom_id` no padrão `sophia:role:<slug>`.
5. Acompanhe o **preview ao vivo** estilo Discord (embed + componentes) e o
   **payload JSON** gerado.
6. Cole a **URL do webhook** do canal e clique em **Enviar para o Discord**.

Também é possível **copiar o JSON**, **baixar o JSON**, **importar um JSON**
(arquivo ou colado) no mesmo formato do payload — importar um payload com
`components` reconstrói o editor de botões/menus —, restaurar o exemplo ou
limpar o editor. Payloads prontos:
[`examples/exemplo-embed.json`](examples/exemplo-embed.json) (só embed) e
[`examples/exemplo-componentes.json`](examples/exemplo-componentes.json)
(embed + botão de link + botão de cargo + menu).

### Webhook × bot (componentes interativos)

| Componente | Via webhook | Exige bot/Gateway |
|---|:---:|:---:|
| Embed e texto | ✅ | — |
| Botão de **link** (abre URL) | ✅ | — |
| Botão de **ação** (primary/secondary/success/danger) | ❌ | ✅ |
| Menu de seleção (*string select*) | ❌ | ✅ |

Ao clicar em enviar com componentes interativos, a ferramenta **avisa** e
pergunta: enviar via webhook só o restante (embed/texto e botões de link,
removendo os interativos) ou cancelar para copiar/baixar o JSON completo e o
bot publicar. O lado do bot (*button roles*: clicar alterna o cargo) está em
[`bot/`](bot/README.md).

### Como criar um webhook no Discord

No servidor: **Configurações do canal → Integrações → Webhooks → Novo webhook**,
escolha o canal, copie a URL e cole no campo da ferramenta.

## Formato do payload

O envio é um `POST` JSON para a URL do webhook (com `?wait=true` para o Discord
confirmar a criação da mensagem), no formato oficial:

```json
{
  "username": "Sophia | MabGeek",
  "avatar_url": "https://…/avatar.png",
  "content": "Texto opcional acima do embed",
  "embeds": [
    {
      "title": "🎮 Novidades da MabGeek",
      "url": "https://…",
      "description": "Confira as **novidades** da semana!",
      "color": 8150271,
      "author": { "name": "MabGeek", "url": "https://…", "icon_url": "https://…/icone.png" },
      "fields": [
        { "name": "📅 Evento", "value": "Live de sábado, às 19h", "inline": true }
      ],
      "thumbnail": { "url": "https://…/thumb.png" },
      "image": { "url": "https://…/banner.png" },
      "footer": { "text": "MabGeek — Desenvolvimento", "icon_url": "https://…/icone.png" },
      "timestamp": "2026-12-13T23:41:00.000Z"
    }
  ]
}
```

Campos vazios são omitidos do payload. A cor é convertida de hex (`#7C5CFF`)
para o inteiro que o Discord espera (`8150271`).

Com componentes, o payload ganha a chave `components` (linhas de ação
`type: 1`; botões `type: 2` com `style` 1–5; menu string `type: 3`):

```json
"components": [
  { "type": 1, "components": [
    { "type": 2, "style": 5, "label": "Visitar a loja",
      "emoji": { "name": "🛒" }, "url": "https://mabgeek.com.br" },
    { "type": 2, "style": 1, "label": "Quero participar",
      "emoji": { "name": "🎮" }, "custom_id": "sophia:role:eventos" }
  ]},
  { "type": 1, "components": [
    { "type": 3, "custom_id": "sophia:interesses",
      "placeholder": "Escolha seus interesses…", "max_values": 2,
      "options": [
        { "label": "Games", "value": "games",
          "description": "Novidades e lançamentos", "emoji": { "name": "🎮" } }
      ] }
  ]}
]
```

Emoji aceita unicode (`🎮`) ou customizado (`nome:id`, `<:nome:id>`,
`<a:nome:id>` para animado). Valores padrão (`min_values`/`max_values` = 1,
`disabled`/`default` falsos) são omitidos.

## Limites do Discord (validados na ferramenta)

| Item | Limite |
|---|---|
| Conteúdo da mensagem | 2.000 caracteres |
| Nome do webhook | 80 caracteres |
| Título do embed | 256 caracteres |
| Descrição | 4.096 caracteres |
| Nome do autor | 256 caracteres |
| Rodapé | 2.048 caracteres |
| Nome do campo | 256 caracteres |
| Valor do campo | 1.024 caracteres |
| Campos por embed | 25 |
| **Total do embed** (título + descrição + autor + rodapé + campos) | **6.000 caracteres** |
| Linhas de ação (componentes) | 5 |
| Botões por linha | 5 (menu ocupa a linha inteira) |
| Label do botão | 80 caracteres |
| `custom_id` (botão de ação/menu) | 100 caracteres, único na mensagem |
| Placeholder do menu | 150 caracteres |
| Opções por menu | 25 |
| Label/value/descrição da opção | 100 caracteres cada; `value` único no menu |
| `min_values` / `max_values` do menu | 0–25 / 1–25, `min ≤ max ≤ nº de opções` |

Os contadores ao lado de cada campo ficam vermelhos ao passar do limite, e o
envio é bloqueado enquanto houver erro de validação.

## Segurança do webhook

- A URL do webhook é um **segredo**: quem tiver a URL pode publicar no canal.
- A ferramenta **não salva** a URL em lugar nenhum — nada de `localStorage`,
  cookies ou envio para terceiros. Ela fica só no campo (tipo `password`) e é
  usada no `POST` direto do seu navegador para o Discord.
- Nunca cole a URL do webhook em chats, prints, commits ou cards públicos.
- Se vazar, apague o webhook no Discord e crie outro (a URL antiga para de
  funcionar na hora).

## Testes

Testes sem dependências:

```bash
node tests/test-payload.mjs                    # payload + componentes (fases 1 e 2)
python3 -m unittest discover -s bot/tests -v   # button roles (lado do bot)
```

O teste Node extrai as funções puras do `index.html`
(`buildPayload`/`validatePayload`/`buildComponents`/`stateFromComponents`/…)
e valida a estrutura gerada, os limites, o round-trip de importação de
`components`, a remoção de interativos para webhook e os exemplos em
`examples/`. O teste Python cobre toggle de cargo, `custom_id`
inválido/desconhecido e persistência JSON.

## Fases

- ✅ **Fase 1** — Builder de embed + preview + envio via webhook.
- ✅ **Fase 2** — Botões/menus no builder e *button roles* no bot
  ([`bot/`](bot/README.md)); falta o teste com bot/webhook reais.
- **Fase 3** — Mensagens agendadas, Components V2 e templates.
- **Fase 4** — Editor visual no Painel Web + slash commands.

## Limitações conhecidas (fases 1 e 2)

- O preview usa um markdown simplificado (negrito, itálico, sublinhado,
  tachado, código inline); o Discord pode renderizar alguns detalhes de forma
  ligeiramente diferente.
- Um embed por mensagem; anexos/upload de arquivos ainda não são suportados
  (imagens apenas por URL).
- Componentes interativos ainda **não foram testados com o bot real** (sem
  acesso ao repositório privado/token por enquanto): o builder, as validações
  e a lógica de *button roles* estão cobertos por testes automatizados, e o
  envio via webhook remove os interativos com aviso. O handler de menu de
  seleção no bot fica para a próxima iteração (o builder já gera o payload).
- O envio depende do navegador conseguir falar com `discord.com`; em redes
  com proxy/firewall restritivo pode falhar com erro de rede.
