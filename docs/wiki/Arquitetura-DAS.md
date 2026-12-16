# Arquitetura e DAS

O **DAS (Documento de Arquitetura de Software)** completo está em
[`docs/architecture.md`](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/architecture.md): visão, contexto,
requisitos, módulos, 9 diagramas UML em Mermaid, decisões (ADRs),
qualidade e escalabilidade.

## Resumo

- **Estilo:** monólito modular em camadas, **Ports & Adapters**
  (domínio → serviços → adaptadores). Padrões em uso: Repository,
  Service, Adapter, DTO, Factory, Strategy e Observer.
- **Stack:** Python 3.12 no back-end, TypeScript no front-end.
  CLI/MVP/SSO/painel usam só a biblioteca padrão; o bot usa `discord.py`
  (dependência opcional `[bot]`) para o Gateway.
- **Módulos:** bot Gateway, painel web + SSO Discord, gerador de embeds,
  cargos por reação, eventos de membros, persistência
  (MongoDB/relacional/JSON), CI/CD, Docker e monitoramento.

## Escalabilidade (Scale Cube X/Y/Z)

- **Y (funcionalidade): bom** — as camadas permitem adicionar módulos
  novos com baixo acoplamento.
- **X (mais servidores/usuários): limitado hoje** — processo único do
  bot e bancos locais (sessão/estado do painel já persistidos no backend
  compartilhado). Caminho futuro: sharding do bot e hospedagem definitiva.
- **Z (particionamento): parcial** — os dados já são chaveados por
  `guild_id` (servidor).

Detalhes, gargalos e gatilhos de evolução: seção de escalabilidade do
[DAS](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/architecture.md).

**Requisito de 1 milhão de usuários:** hoje a Sophia ainda não está apta
para esse volume; o plano em etapas (10 mil → 100 mil → 1 milhão, com
sharding, painel stateless, bancos gerenciados, cache/filas e nuvem)
está em [Escalabilidade](Escalabilidade.md) e no documento completo
[`docs/scalability.md`](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/scalability.md).

## Veja também

- [Padrão de desenvolvimento](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/development-standard.md) —
  Git Flow + design patterns aprovados.
- [API](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/api.md) e [OpenAPI](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/openapi.yaml).
- [Banco de dados e MER](Banco-de-dados-MER.md).
