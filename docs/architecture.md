# Arquitetura da Sophia

Visão de como a Sophia está organizada **hoje**, das decisões que sustentam o
desenho e do que ainda é planejado. Para o padrão de código em si, veja
[development-standard.md](development-standard.md).

## O que a Sophia é hoje

A Sophia é a assistente da MabGeek no Discord. O núcleo atual é um cliente
**somente leitura** da API REST oficial do Discord (v10): lista servidores e
canais, lê mensagens recentes e baixa anexos dos canais da equipe, com saída
em JSON — para recuperar roteiros, pautas e arquivos e organizá-los. Ao lado
do núcleo, o **gerador de embeds** permite montar e publicar mensagens ricas
(embeds, botões e menus) nos canais.

## Peças do sistema

| Peça | Onde | Papel |
|---|---|---|
| Cliente Discord + CLI | `src/mabgeek_discord/` | Fala com a API REST v10 (somente leitura) e expõe comandos com saída JSON |
| Front-end de tipos | `frontend/` | Tipos TypeScript que espelham a saída JSON + formatação |
| Gerador de embeds (web) | `embed-generator/index.html` | Builder visual de embeds/componentes, preview e envio via webhook |
| Button roles (bot) | `embed-generator/bot/button_roles.py` | Responde a cliques em botões de cargo alternando o cargo do membro |
| Testes | `tests/`, `embed-generator/tests/`, `embed-generator/bot/tests/` | Transporte falso e lógica pura, sem rede e sem token real |

## Diagrama

```mermaid
flowchart LR
    subgraph Equipe
        CLI[CLI<br/>python -m mabgeek_discord]
        WEB[Gerador de embeds<br/>index.html]
    end
    subgraph Sophia
        CORE[Cliente Discord<br/>src/mabgeek_discord]
        BOT[Bot Sophia<br/>Gateway + button roles]
    end
    DISCORD[(Discord<br/>API REST v10 / Gateway)]
    CANAL[Canal da equipe]

    CLI --> CORE -->|somente leitura, JSON| DISCORD
    WEB -->|webhook: embed + botão de link| CANAL
    WEB -.->|JSON com componentes interativos| BOT
    BOT -->|publica e recebe cliques| CANAL
    BOT --- DISCORD
```

Em texto: a CLI consulta o Discord pela API REST e devolve JSON; o gerador
publica embeds e botões de link direto por webhook, sem token do bot; botões
de ação e menus precisam ser publicados pelo bot conectado ao Gateway, que
também recebe os cliques e alterna cargos.

## Decisões e porquês

- **Somente leitura no núcleo.** A Sophia nasceu para recuperar conteúdo da
  equipe sem risco de alterar os canais. Publicação acontece por caminhos
  explícitos e auditáveis (webhook e bot), não pela CLI de consulta.
- **Biblioteca padrão no cliente Python.** Sem dependência de runtime, o
  cliente roda em qualquer ambiente com Python 3.12 e o teste usa transporte
  falso injetável — rápido e sem rede.
- **JSON como contrato.** A saída da CLI é JSON e o front-end TypeScript
  espelha esses tipos: um único formato entre back, front e documentos.
- **Token só por variável de ambiente.** `DISCORD_BOT_TOKEN` nunca entra no
  repositório; o mesmo vale para URL de webhook (ver [operations.md](operations.md)).
- **Design patterns na medida.** Camadas claras e padrões conhecidos
  (Repository, Service, Adapter, DTO, injeção de dependência) sem
  microserviços nem abstração prematura. O módulo de button roles é o exemplo
  de referência: Repository + Service + Handler (Ports & Adapters), com a
  lógica pura testável sem discord.py.
- **Construído do zero.** O gerador de embeds tem identidade MabGeek e não
  copia código de terceiros sem licença.

## Limites atuais

- A CLI não escreve no Discord (por desenho) e o núcleo ainda não é um bot
  de comandos completo neste repositório.
- Componentes interativos (botões de ação e menus) ainda **não foram
  testados com o bot real**; a lógica está coberta por testes automatizados.
  O handler de menu de seleção no bot fica para a próxima iteração — o
  builder já gera e valida o payload.
- Persistência dos button roles em arquivo JSON local, até a Sophia definir
  banco — basta uma nova implementação do Repository.
- Um embed por mensagem no gerador; imagens apenas por URL.

## Planejado (ainda não existe)

- **Fase 3 do gerador:** mensagens agendadas, Components V2 e templates.
- **Fase 4 do gerador:** editor visual no Painel Web + slash commands.
- Proteção formal das branches `main`/`develop` no GitHub (requer
  administrador) e primeiro ciclo de `release/*` com tag SemVer.
- Migração da operação para VM/AWS, conforme decisão da casa (ver
  [operations.md](operations.md)).
