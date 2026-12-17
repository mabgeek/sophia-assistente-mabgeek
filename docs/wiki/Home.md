# Sophia — Assistente MabGeek

Bem-vindo à wiki da **Sophia**, a assistente do Discord da MabGeek
(Divisão de Fábrica de Sistemas).

> Esta wiki é versionada no repositório, em `docs/wiki/`, junto ao código.
> A documentação detalhada continua em [`docs/`](../README.md) — aqui fica o
> mapa rápido, com links para o documento completo de cada assunto.

## O que a Sophia faz

- **Bot online no Discord** (Gateway): presença, comandos (`!ping`,
  `!status`, `!help`), resposta a menções e botões de cargo.
- **Qualquer servidor pode convidar** (bot público, convite OAuth2 com
  permissões mínimas, configuração por servidor).
- **Painel web** com login Discord (SSO): cada dono/admin configura a
  Sophia nos seus servidores.
- **Área de administração do time** (visão privada): login usuário/senha
  próprio de cada membro, perfis e permissões (RBAC), dashboard de status
  e registro de eventos/auditoria.
- **Cargos por reação** estilo Carl-bot: painéis emoji → cargo com modos
  normal, unique, binding, verify, drop e reversed.
- **Boas-vindas e despedida**: embeds automáticos na entrada/saída de
  membros, com canal de destino configurável.
- **Gerador de embeds** via webhook, com templates e Components V2.
- **MVP somente leitura**: listar servidores/canais, ler mensagens e
  baixar/organizar anexos (arquivo local/Dropbox).

## Páginas desta wiki

| Página | Assunto |
|---|---|
| [Arquitetura e DAS](Arquitetura-DAS.md) | Camadas, módulos, UML, decisões e escalabilidade |
| [Especificação técnica](Especificacao-tecnica.md) | Todas as funcionalidades, status honesto e rastreabilidade |
| [Instalação e VM](Instalacao-e-VM.md) | Subir a Sophia do zero, na VM ou local |
| [Painel e administração](Painel-e-administracao.md) | Visão pública × visão do time, RBAC, auditoria |
| [Banco de dados e MER](Banco-de-dados-MER.md) | MongoDB + relacional, modelo de dados |
| [CI/CD e Docker](CI-CD-e-Docker.md) | Testes automáticos, atualização e containers |
| [Pipelines e ambientes](Pipelines-e-ambientes.md) | Esteiras dev/teste/homologação/produção blue e green, gates e GMUD |
| [Ambientes e URLs](Ambientes-e-URLs.md) | URLs de cada ambiente e estado honesto (a publicar/no ar) |
| [Monitoramento](Monitoramento.md) | Prometheus, Grafana e alertas |
| [Escalabilidade](Escalabilidade.md) | Plano para 1 milhão de usuários: avaliação, etapas e gatilhos |
| [Segurança](Seguranca.md) | Segredos, rotação, 2FA, RBAC, backup e checklist de produção |
| [Contribuindo e Git Flow](Contribuindo-Git-Flow.md) | Branches, PRs, revisão e padrão do time |
| [Publicar na wiki do GitHub](Publicar-na-wiki-do-GitHub.md) | Como levar estas páginas para a aba Wiki |

## Links rápidos

- [README do projeto](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/README.md)
- [Índice completo da documentação](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/README.md)
- [Primeiros passos](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/getting-started.md)
- [Referência da API](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/api.md) · [OpenAPI](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/openapi.yaml)
- [CHANGELOG](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/CHANGELOG.md)

## Regras de ouro

- **Segredo nenhum** em código, documento, card ou chat: token, Client
  Secret e senhas só em variável de ambiente / cofre seguro.
- Documentação muda **no mesmo PR** do código que ela descreve.
- Tudo que o time faz ganha **card no Trello**; impedimento vai para a
  lista **Bloqueados**.

- [Acesso ao banco por perfil](Acesso-ao-banco-por-perfil.md) — QA, arquitetos, TL, sustentação e DBA por ambiente; infra provê, sem credenciais.
