# Operação da Sophia

Guia de quem mantém a Sophia no ar: token, segurança, rotina e
troubleshooting básico. Desenvolvimento fica em
[contributing.md](contributing.md); setup local em
[getting-started.md](getting-started.md).

## Token do bot

- O token é lido **somente** da variável de ambiente `DISCORD_BOT_TOKEN`,
  exportada no ambiente de execução a partir do **cofre seguro**.
- O token nunca fica em código, arquivo versionado, `.env` commitado, card do
  Trello, print ou chat.
- Permissões mínimas: o bot só recebe o acesso necessário ao trabalho dele
  (para button roles, **Manage Roles** e posição na hierarquia acima dos
  cargos alternados).

### Rotação de token (vazamento ou suspeita)

1. Gere um **novo token** no portal de desenvolvedores do Discord —
   o antigo deixa de valer.
2. Atualize o cofre seguro e a variável de ambiente do processo do bot.
3. Reinicie/valide o bot online com o token novo.
4. Registre o ocorrido em card na lista **Bloqueados**/segurança e avise o
   Sr. Cléo. Apagar commit ou mensagem **não** desvaza segredo: rotacionar é
   o que resolve.

> Histórico: em 13/12/2026 houve suspeita de chave exposta em canal da
> equipe; em 14/12/2026 o Sr. Cléo confirmou novo token gerado e bot online,
> autorizando remover o impedimento.

## O que nunca postar

- Token do bot, URL de webhook, chave de API, senha ou `.env` real — em
  nenhum canal, card, PR, print ou documento.
- Print de tela com segredo visível (campo de webhook/token preenchido).
- Arquivo com credencial em canal de arquivos da equipe.

Achou um segredo exposto? Não reproduza o valor: avise o Sr. Cléo, registre
card de segurança e rotacione (acima).

## Bot online — rotina de conferência

1. Processo do bot em execução no ambiente vigente (hoje, ambiente do
   Sr. Cléo; migração para VM/AWS é decisão planejada da casa).
2. Sophia aparece online no servidor e responde às interações esperadas
   (ex.: clique em botão de cargo alterna o cargo com resposta ephemeral).
3. CLI de consulta funcionando: `python -m mabgeek_discord guilds` retorna JSON.
4. Board do Trello sem impedimento esquecido em **Bloqueados**.

Publicação de versão segue o Git Flow: `release/<versao>` → `main` com tag
SemVer `vX.Y.Z` e entrada no [CHANGELOG](../CHANGELOG.md) — ver
[GIT-FLOW.md](../GIT-FLOW.md).

## Troubleshooting básico

| Sintoma | Verificar primeiro |
|---|---|
| CLI retorna erro de autenticação | `DISCORD_BOT_TOKEN` exportado e atual (houve rotação?) |
| Bot offline no servidor | Processo em execução; token válido; rede do ambiente |
| Botão de cargo não alterna | Mensagem publicada pelo bot (não por webhook comum); `custom_id` no padrão `sophia:role:<slug>` com atribuição cadastrada; permissão Manage Roles; hierarquia de cargos |
| Embed não envia pelo gerador | Validações de limite na ferramenta; URL de webhook correta e do canal certo; rede/proxy bloqueando `discord.com` |
| Componente interativo “sumiu” no envio | Comportamento esperado via webhook: botões de ação/menus exigem o bot — use o JSON completo publicado pelo bot (ver [embed-generator.md](embed-generator.md)) |
| Menu de seleção não responde | Handler de seleção no bot ainda é próxima iteração; hoje o bot trata botões de cargo |

Persistiu? Registre card em **Bloqueados** com sintoma, o que já foi
verificado e de quem depende — sem colar segredo nenhum no card.
