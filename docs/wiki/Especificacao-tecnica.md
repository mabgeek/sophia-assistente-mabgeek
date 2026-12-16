# Especificação técnica — todas as funcionalidades

A especificação completa da Sophia fica em
[`docs/especificacao-tecnica.md`](../especificacao-tecnica.md)
(v1, 2026-12-16, para revisão do Michel e do Sr. Cléo). Esta página é o
resumo de navegação; o documento principal é a fonte.

## O que tem lá

- **Todas as funcionalidades por jornada/módulo**, cada uma com objetivo,
  atores/permissões, fluxo, regras, entradas/saídas, dados por
  `guild_id`, erros, segurança, critérios de aceite e **status honesto**:
  mergeado, PR aberto, preparado local, planejado ou fora de escopo.
- Janela principal/Painel de controle, convite multi-servidor, SSO,
  sessão rolante de 7 dias, breadcrumb/estado/favoritos e gerenciamento
  de sessões.
- Administração do time com RBAC e CRUD completo; modelo
  empresa/token da Jornada 1 como preparado local, ainda sem push.
- Módulos do painel por servidor (seis com dados reais; moderação,
  suporte, conteúdo e voz preparados localmente; plano planejado).
- Bot Gateway, cargos por reação/botão, boas-vindas/despedida, gerador
  de embeds, CLI e sync somente leitura.
- Persistência MongoDB/relacional/JSON, segurança/LGPD, monitoramento,
  patch notes a cada merge e qualidade/CI.
- Planos/assinatura com a **tabela oficial** Premium Básico R$ 34,99 /
  Completo R$ 59,99 (Sr. Cléo, 2026-12-16), MVP de 35 funcionalidades,
  jornadas e épicos.
- Pipelines dev/teste/homologação/produção blue/green com GMUD como
  gate, escala para 1 milhão de usuários por gatilhos e fora de escopo
  explícito (selfbot, clonar servidor, streaming, apostas com custódia).
- **Matriz de rastreabilidade** funcionalidade → código → documento →
  PR → card → teste → status, decisões, perguntas abertas com dono e
  glossário.

## Regras de ouro desta especificação

- Status nunca inflado: PR aberto não é entrega, cópia local não está
  no Git e planejado não é funcionalidade.
- Mudou funcionalidade ou status, atualiza a especificação **no mesmo
  PR**, junto de documentação, card, patch notes e CHANGELOG.
- Segredo nenhum: variáveis só pelo nome.

## Veja também

- [Home](Home.md) · [Arquitetura e DAS](Arquitetura-DAS.md) ·
  [Painel e administração](Painel-e-administracao.md) ·
  [Pipelines e ambientes](Pipelines-e-ambientes.md) ·
  [Índice da documentação](../README.md)
