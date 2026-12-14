# Changelog — Sophia — Assistente Mab Geek

Todas as mudanças relevantes deste projeto são registradas aqui, seguindo
[Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e
[Versionamento Semântico](https://semver.org/lang/pt-BR/) (MAJOR.MINOR.PATCH).

## [Não lançado]

### Alterado
- Projeto renomeado de "Robô de integração com o Discord (Projeto 001)"
  para **Sophia — Assistente Mab Geek** (pasta `sophia-assistente-mabgeek/`),
  mantida a versão 0.1.0 e o pacote Python `mabgeek_discord` por
  compatibilidade de imports.

### Planejado
- Criar o bot com a conta oficial do Discord da Mab Geek, convidá-lo ao
  servidor somente com leitura (View Channel + Read Message History) e
  guardar o token no cofre seguro.

## [0.1.0] - 2026-12-13

### Adicionado
- Cliente Python somente leitura da API REST oficial do Discord (v10):
  listar servidores, listar canais, ler mensagens recentes e baixar anexos,
  com saída em JSON.
- CLI `python -m mabgeek_discord` com subcomandos `guilds`, `channels`,
  `messages` e `download`.
- Token lido somente da variável de ambiente `DISCORD_BOT_TOKEN`
  (nunca em código, arquivo ou chat).
- Front-end TypeScript com tipos espelhando a saída JSON e funções de
  formatação.
- Testes automatizados (pytest, transporte falso, sem rede) e esteira de
  integração contínua (lint + testes + build do front-end).
- Código-fonte comentado em português (docstrings e comentários).
