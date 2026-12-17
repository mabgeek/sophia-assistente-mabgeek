# Acesso ao banco por perfil

Resumo da regra de acesso aos bancos da Sophia (MongoDB e PostgreSQL) por perfil. O documento completo e vigente fica no Git: [docs/database-access-by-role.md](../database-access-by-role.md).

> **Sem credenciais aqui nem no Git.** Senha, token, string de conexão com segredo, chave ou dump nunca entram em Wiki, PR, issue, chat ou planilha. A **infraestrutura provê** o acesso aprovado e entrega a credencial individual pelo cofre/canal seguro oficial definido por ela.

## Matriz rápida

Legenda: **R** leitura · **W** escrita · **ADM** administração · **T** temporário, aprovado e com prazo · **—** sem acesso direto.

| Perfil | Desenvolvimento | Teste | Homologação | Produção |
|---|---|---|---|---|
| QA | R/W em dados de teste | R/W em dados de teste | R | — (R mascarada **T** com aprovação) |
| Arquitetos | R | R | R | R mascarada/agregada **T**; sem W/DDL direto |
| Tech Leader (TL) | R/W quando necessário | R | R | R **T** justificada; aprova acessos/migrations |
| Sustentação | R | R | R | R limitada **T** p/ incidente; W só por script revisado |
| DBA | ADM | ADM | ADM | ADM com conta separada e auditoria |
| Infraestrutura | Provê conta/rede | Provê conta/rede | Provê conta/rede | Provê conta/rede; sem uso do dado por padrão |

## Regras que valem para todos

- Conta **individual**, menor privilégio, ambiente e prazo definidos; nada de usuário compartilhado nem conta da aplicação.
- Produção é exceção: temporário, justificado, aprovado pelo TL (e pelo DBA quando envolver produção, DDL ou administração) e registrado.
- DDL, migration e correção de dados por PR/script revisado; em produção, na janela/GMUD aplicável — nunca ajuste manual ad hoc.
- Dado pessoal: preferir mascarado/agregado/teste (LGPD); exportação de produção só com aprovação e destino seguro.
- Emergência (break-glass): TL autoriza acesso temporário de sustentação/DBA vinculado ao incidente; depois revoga e revisa os logs.
- Acesso expira no prazo aprovado; TL/DBA revisam acessos periodicamente e a infra revoga quem mudou de perfil ou saiu do projeto.

## Como pedir

Pelo canal oficial definido pela infraestrutura, **sem nenhuma credencial**: nome/usuário, perfil (QA, arquiteto, TL, sustentação ou DBA), ambiente, banco (MongoDB/PostgreSQL), nível pedido, justificativa, prazo e aprovadores. Fluxo: solicitante pede → TL aprova → DBA valida grant mínimo (produção/DDL/ADM) → **infra provê** conta, rede e expiração e entrega a credencial pelo canal seguro → confirmação no chamado sem colar segredo → revogação/expiração ao fim do prazo.

## Veja também

- [Banco de dados e MER](Banco-de-dados-MER.md)
- [Segurança](Seguranca.md)
- [Pipelines e ambientes](Pipelines-e-ambientes.md)
- [Home](Home.md)
