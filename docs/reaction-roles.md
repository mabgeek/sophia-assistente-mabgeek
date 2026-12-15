# Cargos por reação (reaction roles)

Painéis de cargos por reação no estilo Carl-bot: um administrador monta o
painel no **painel web da Sophia**, ela publica a mensagem com as reações e
os membros ganham/removem cargos ao reagir. Card do Trello:
<https://trello.com/c/DBTR0zxV>.

> Referência é só o **comportamento** (Carl-bot/Loritta). Nenhum código ou
> asset de terceiros foi copiado; a implementação é da MabGeek, nas camadas
> de sempre (domínio/serviço/Repository em
> `src/mabgeek_discord/bot/reaction_roles.py`, Gateway em `bot/adapter.py`,
> rotas/GUI em `panel/`).

## Como funciona (passo a passo)

1. **Crie os cargos antes**, no Discord (Configurações do servidor →
   Cargos). A Sophia não cria cargos.
2. Confira as permissões da Sophia no servidor: **Gerenciar cargos**,
   **Adicionar reações**, **Enviar mensagens**, **Incorporar links**,
   **Ver canal**, **Ler histórico** e **Gerenciar mensagens** (esta última
   para remover a reação do membro nos modos `verify`/`drop`). O link de
   convite (`invite-url`) já pede todas elas, sem `Administrator`.
3. **Hierarquia**: arraste o cargo da Sophia para **acima** de todos os
   cargos que os painéis vão atribuir. Se o cargo dela estiver abaixo, o
   Discord recusa e nada acontece (o bot registra um aviso no log).
4. Abra o painel web, entre com o Discord, escolha o servidor e desça até
   **Cargos por reação**.
5. Escolha o **canal**, título/descrição do embed, o **modo** e os pares
   **emoji → cargo** (emoji Unicode, ex.: 🎮, ou customizado no formato
   `<:nome:id>`). Salve o painel.
6. Clique em **Publicar**: a Sophia posta o embed no canal e adiciona as
   reações na ordem dos pares. Para usar uma **mensagem que já existe**,
   preencha o ID dela antes de publicar — ela só adiciona as reações.
7. Pronto: membros reagem e recebem/removem cargos. Editar o painel e
   publicar de novo recoloca as reações; excluir o painel no site não
   apaga a mensagem no Discord (apague manualmente se quiser).

Limite do Discord: **20 reações distintas por mensagem**, logo no máximo
20 pares por painel. Cada emoji só pode apontar para um cargo no painel.

## Modos

| Modo | Ao reagir | Ao remover a reação |
|---|---|---|
| `normal` | dá o cargo | tira o cargo |
| `unique` | dá o cargo e tira os outros cargos do painel | tira o cargo |
| `binding` | dá o cargo (se já tiver outro do painel, não troca e a reação é removida) | **não** tira o cargo |
| `verify` | dá o cargo e a Sophia remove a reação | nada |
| `drop` | tira o cargo e a Sophia remove a reação | nada |
| `reversed` | tira o cargo | dá o cargo |

Exemplos: cores com `unique`; aceite de regras com `verify`; sair de um
cargo de avisos com `drop`; escolha definitiva de time com `binding`.

## Ligar/desligar por servidor

Nas preferências do servidor no painel, **Cargos por reação ligados**
(`reaction_roles_enabled`, padrão ligado) desliga todos os painéis daquele
servidor sem apagá-los.

## Por baixo dos panos

- Painéis ficam em `reaction_roles.json` (variável
  `SOPHIA_REACTION_ROLES_FILE`), JSON compartilhado entre painel e bot —
  os dois processos precisam apontar para o **mesmo arquivo** (mesma
  máquina/pasta, como os demais JSON). Formato em `docs/api.md` §6.7.
- O bot escuta os eventos **raw** de reação (`guild_reactions`), então
  funciona mesmo com a mensagem fora do cache e após reiniciar o bot.
  Reações de bots (inclusive as da própria Sophia ao publicar) são
  ignoradas. A intent privilegiada de membros não é necessária: quando
  preciso, o membro é buscado via REST.
- Publicar usa a API REST do Discord com o token do bot **só no back-end**
  do painel (`DISCORD_BOT_TOKEN`); o token nunca vai para o navegador.
- Rotas HTTP, validações e erros: `docs/api.md` §3.13–§3.15 e
  `docs/openapi.yaml`.

## Problemas comuns

| Sintoma | Causa provável |
|---|---|
| Reagir não faz nada | cargo da Sophia abaixo do cargo do painel; falta *Gerenciar cargos*; painel desligado nas preferências; bot offline |
| Publicar retorna erro 502 | Sophia sem permissão no canal (ver/enviar/reagir), canal/mensagem apagados, emoji customizado de outro servidor sem acesso |
| Reação do membro não some no `verify`/`drop` | falta *Gerenciar mensagens* para a Sophia naquele canal |
| Emoji customizado recusado | formato errado: use `<:nome:id>` (ou `<a:nome:id>` animado) de um emoji que a Sophia enxerga |
