# Segurança

Resumo das boas práticas de segurança da Sophia. O guia completo, com
procedimento de rotação, resposta a incidente e checklist de produção,
está em [`docs/security.md`](../security.md).

## Regras que valem sempre

- **Segredo nenhum** em código, documento, card, chat ou print: token,
  Client Secret e senhas só em variável de ambiente/cofre. Apareceu em
  algum lugar → é tratado como exposto e **rotacionado** (novo token no
  Developer Portal, ambiente atualizado, bot/painel reiniciados).
- **2FA ligado** nas contas do time: GitHub, Discord, Slack e Trello.
  Cada pessoa com a própria conta — nada de senha compartilhada.
- **Permissões mínimas** do bot (nunca Administrador) e cargo da Sophia
  só acima dos cargos que ela atribui.
- **Administração do painel** com usuário/senha individuais, senhas só
  como hash e **RBAC** (usuário → perfil → permissões →
  funcionalidades): cada um com o perfil mínimo para o seu trabalho.
- **Auditoria** de tudo que acontece no painel, com quem fez e quando;
  monitoramento com Prometheus/Grafana e alertas.

## Antes de produção

- Proteção das branches `main`/`develop` (PR + aprovação do Tech Leader
  + checks do CI verdes) e CI/SonarQube ativados no GitHub.
- Painel atrás de **HTTPS** (reverse proxy), redirect URI HTTPS no
  Developer Portal; bancos e monitoramento fora da internet.
- Senhas dos bancos/Grafana trocadas dos valores de exemplo.
- **Backup** de MongoDB/PostgreSQL fora da VM, com restauração testada.
- Dependências atualizadas e checklist completo conferido em
  [`docs/security.md`](../security.md).

## Veja também

- [Painel e administração](Painel-e-administracao.md)
- [CI/CD e Docker](CI-CD-e-Docker.md)
- [Monitoramento](Monitoramento.md)
- [Banco de dados e MER](Banco-de-dados-MER.md)
