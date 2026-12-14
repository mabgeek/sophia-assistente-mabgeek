# Sophia — Button Roles (lado do bot, fase 2)

Módulo Python que responde aos cliques nos **botões de ação** criados no
gerador de embeds: clicar num botão com `custom_id` no padrão
`sophia:role:<slug>` **alterna** (toggle) o cargo associado no membro —
clicou, ganhou o cargo; clicou de novo, perdeu.

> ⚠️ Botões de ação e menus de seleção são **interativos**: só funcionam com
> o bot Sophia conectado ao **Gateway** do Discord. Via webhook, só botões de
> **link** funcionam. Este módulo é a parte que roda no processo do bot;
> ele **não contém token nem segredo nenhum**.

## Arquitetura (design patterns)

| Peça | Padrão | Responsabilidade |
|---|---|---|
| `RoleBindingRepository` (+ implementações em memória e JSON) | Repository | Persistir as atribuições `custom_id -> role_id` |
| `RoleToggleService` | Service | Regra pura de alternar o cargo (sem discord.py) |
| `ButtonRoleInteractionHandler` + `MemberPort` | Handler / Ports & Adapters | Traduzir o clique para o service, desacoplado do Discord |
| `build_discord_cog(bot, service)` | Adapter | Ligação fina com o discord.py (import preguiçoso) |

A lógica pura não exige discord.py instalado — os testes rodam só com a
biblioteca padrão.

## Convenção de custom_id

```
sophia:role:<slug>     ex.: sophia:role:eventos, sophia:role:games
```

- `<slug>`: minúsculas, dígitos, `-` e `_` (máx. 64 caracteres).
- É o mesmo `custom_id` que você digita no builder de componentes do
  `index.html`. Cada botão de cargo precisa de um `custom_id` único e de uma
  atribuição cadastrada aqui — botão sem atribuição responde ao membro que o
  cargo ainda não foi associado.

## Configuração (variáveis de ambiente, sem segredos)

| Variável | Descrição | Padrão |
|---|---|---|
| `SOPHIA_BUTTON_ROLES_FILE` | Arquivo JSON com as atribuições | `button_roles.json` |
| `SOPHIA_BUTTON_ROLE_BINDINGS` | JSON opcional com atribuições iniciais (semeia/atualiza o arquivo) | — |

Exemplo de atribuições iniciais:

```bash
export SOPHIA_BUTTON_ROLE_BINDINGS='[
  {"custom_id": "sophia:role:eventos", "role_id": 123456789012345678, "label": "Eventos"},
  {"custom_id": "sophia:role:games",   "role_id": 234567890123456789, "label": "Games"}
]'
```

Formato do arquivo persistido: lista de objetos
`{"custom_id", "role_id", "label"}`, escrita de forma atômica.

## Integração com a Sophia (discord.py)

Quando o acesso ao repositório/token da Sophia for liberado, a integração é:

```python
from button_roles import (
    RoleToggleService, build_discord_cog, create_repository_from_env,
)

repository = create_repository_from_env()
service = RoleToggleService(repository)
await bot.add_cog(build_discord_cog(bot, service))
```

Pré-requisitos no servidor do Discord:

1. A Sophia precisa da permissão **Manage Roles** (Gerenciar Cargos).
2. O cargo da Sophia precisa estar **acima**, na hierarquia, de todos os
   cargos que ela alterna — senão o Discord recusa a alteração.
3. A mensagem com os botões precisa ser publicada **pelo bot** (o JSON
   gerado na ferramenta web pode ser copiado/baixado e enviado pelo bot);
   mensagens de webhook comum não entregam cliques de componentes interativos.
4. O token do bot fica na configuração própria da Sophia (variável de
   ambiente do processo), nunca neste módulo nem no repositório.

As respostas ao membro são **ephemeral** (só quem clicou vê).

## Testes

Sem dependências (só biblioteca padrão):

```bash
python3 -m unittest discover -s bot/tests -v
```

Cobrem: toggle adicionar/remover, independência entre botões, `custom_id`
inválido/desconhecido, handler com membro falso, persistência JSON
(round-trip + delete) e criação do repository a partir do ambiente.

## Limitações atuais

- Menus de seleção (`string select`) já são gerados pela ferramenta web e
  validados, mas o handler de seleção no bot (ex.: escolher vários cargos de
  uma vez) fica para a próxima iteração — hoje o cog trata botões de cargo.
- Persistência em arquivo JSON local; quando a Sophia tiver banco definido,
  basta uma nova implementação de `RoleBindingRepository`.
- Ainda **não testado com o bot real** (sem acesso ao token/repositório
  privado por enquanto); a lógica está coberta por testes unitários.
