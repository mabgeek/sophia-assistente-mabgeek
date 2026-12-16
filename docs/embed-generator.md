# Gerador de embeds via webhooks

Ferramenta interna da MabGeek para montar embeds e componentes (botões e
menus de seleção) do Discord, com preview ao vivo e validações dos limites
oficiais. Construída do zero, com identidade MabGeek — sem copiar código de
terceiros sem licença.

- **Código:** `embed-generator/` (`index.html` autocontido, sem dependências
  e sem build; exemplos em `embed-generator/examples/`).
- **Lado do bot:** `embed-generator/bot/button_roles.py` (*button roles*).
- **Card de referência:** Trello nº 17, “[SOPHIA] Gerador de embeds via webhooks”.

## Estado das fases

| Fase | Entrega | Estado |
|---|---|---|
| 1 | Builder de embed + preview + envio via webhook | ✅ pronta |
| 2 | Botões/menus no builder + button roles no bot | ✅ pronta, falta teste com webhook/bot reais |
| 3 | Mensagens agendadas locais, Components V2 e templates | ✅ pronta (disparo local, página aberta) |
| 4 | Editor visual no Painel Web + slash commands | 🟡 slash/comando entregues (`!embed` e `/embed` no bot, com permissão de gerenciar mensagens/servidor); editor visual no painel segue planejado |

## Como usar (resumo)

1. Abra `embed-generator/index.html` no navegador (ou sirva a pasta com
   `python3 -m http.server 8000`).
2. Monte a **mensagem** (nome/avatar do webhook, texto opcional), o **embed**
   (título, descrição, cor, autor, campos, imagens, rodapé) e os
   **componentes** (linhas de ação com botões e menus).
3. Acompanhe o **preview ao vivo** e o **payload JSON**; os contadores
   avisam quando um limite do Discord é excedido e o envio é bloqueado.
4. Para publicar via webhook: crie o webhook no canal
   (**Configurações do canal → Integrações → Webhooks → Novo webhook**), cole
   a URL no campo da ferramenta e clique em **Enviar para o Discord**.
5. Também dá para **copiar/baixar o JSON** e **importar um JSON** existente —
   importar payload com `components` reconstrói o editor de botões/menus, e
   payload Components V2 reconstrói o editor V2.
6. **Fase 3:** templates com variáveis `{{nome}}` (embutidos + salvos,
   exportar/importar JSON), mensagens agendadas locais (uma vez/diário/
   semanal, exportar/importar JSON) e Components V2 (container com Text
   Display, separador, seção com thumbnail e galeria; `flags: 32768`, sem
   `content`/`embeds` na mesma mensagem).

## Webhook × bot

| Componente | Via webhook | Exige bot/Gateway |
|---|:---:|:---:|
| Embed e texto | ✅ | — |
| Botão de **link** (abre URL) | ✅ | — |
| Botão de **ação** (primary/secondary/success/danger) | ❌ | ✅ |
| Menu de seleção (*string select*) | ❌ | ✅ |

Se houver componentes interativos ao enviar, a ferramenta avisa e oferece:
enviar via webhook só o restante (embed/texto e botões de link) ou cancelar
para copiar/baixar o JSON completo e o bot publicar.

## Button roles (lado do bot)

Botões de cargo usam a convenção de `custom_id`:

```text
sophia:role:<slug>     ex.: sophia:role:eventos, sophia:role:games
```

Clicar alterna o cargo do membro (ganhou/perdeu), com resposta *ephemeral*
(só quem clicou vê). Arquitetura em design patterns — Repository
(atribuições `custom_id -> role_id`, em memória ou JSON), Service (regra pura
de toggle) e Handler/Adapter para o discord.py — detalhada em
`embed-generator/bot/README.md`.

Pré-requisitos no servidor: permissão **Manage Roles** para a Sophia, cargo
dela acima dos cargos alternados na hierarquia e mensagem publicada pelo bot.

## Limites validados (principais)

Conteúdo 2.000 caracteres; título 256; descrição 4.096; até 25 campos;
total do embed 6.000; até 5 linhas de ação; até 5 botões por linha (menu
ocupa a linha inteira); label do botão 80; `custom_id` 100 e único; menu com
até 25 opções. Tabela completa no `embed-generator/README.md`.

## Segurança

- A URL do webhook é **segredo**: quem tem a URL publica no canal. A
  ferramenta não salva a URL em lugar nenhum; ela fica só no campo e vai
  direto do navegador para o Discord. Templates/agendamentos usam
  `localStorage`, mas sempre sem URL de webhook/token (removidos ao
  salvar/exportar). Agendamento local só dispara com a página aberta e o
  webhook preenchido; 24h exige bot/servidor.
- Nunca cole URL de webhook em chat, print, commit ou card.
- Vazou? Apague o webhook no Discord e crie outro — a URL antiga para de
  funcionar na hora. Ver [operations.md](operations.md).

## Como testar

```bash
node embed-generator/tests/test-payload.mjs
python3 -m unittest discover -s embed-generator/bot/tests -v
```

Sem dependências, sem rede e sem segredo: cobrem payload, componentes,
limites, round-trip de importação, remoção de interativos para webhook,
templates (variáveis/exportação), agendamento (recorrência/vencimento),
Components V2 e a lógica de toggle de cargos.
