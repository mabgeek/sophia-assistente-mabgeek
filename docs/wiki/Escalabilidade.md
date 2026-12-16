# Escalabilidade — rumo a 1 milhão de usuários

A Sophia precisa, no futuro, atender clientes simultâneos em escala de
**1 milhão de usuários** (requisito registrado por Dohko em 15/12/2026).
O plano completo está em
[`docs/scalability.md`](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/scalability.md).

## Avaliação honesta

Hoje a Sophia **não está apta** para esse volume — e tudo bem: ela está
no estágio certo para o uso atual. Os limites são de operação, não de
desenho:

- Bot em **um processo só**, sem sharding (o Discord exige sharding a
  partir de ~2.500 servidores).
- Painel em **um processo** (sessão/estado já persistidos no servidor; réplicas pedem banco compartilhado, proxy e HTTPS).
- Bancos **locais na VM**, sem replica set nem backup fora da máquina.
- **Sem cache nem filas**: rajada de eventos é processada de forma
  síncrona.
- Hospedagem **local** (VM), sem HTTPS público nem alta disponibilidade.

A base ajuda: monólito modular com Ports & Adapters e dados chaveados
por servidor (`guild_id`) permitem evoluir trocando adaptadores e
infraestrutura, sem reescrever o domínio.

## Caminho em etapas

| Etapa | Faixa | O que entra |
|---|---|---|
| 0 — Hoje | até ~10 mil usuários | VM + Docker, monitoramento, CI/CD |
| 1 — Produção sólida | ~10 mil | Nuvem com HTTPS, bancos gerenciados, sessões em Redis, verificação do bot |
| 2 — Escala horizontal | ~100 mil | Sharding do bot, réplicas do painel, cache e fila de eventos |
| 3 — Grande escala | ~1 milhão | Clusters de shards, MongoDB sharded, réplicas de leitura, testes de carga |

Cada etapa tem **gatilho medido** (guilds, CPU, atraso em rajada) — não
se investe por vaidade nem se espera quebrar.

## Veja também

- [Arquitetura e DAS](Arquitetura-DAS.md) — Scale Cube X/Y/Z e decisões.
- [Banco de dados e MER](Banco-de-dados-MER.md) — chave `guild_id`.
- [Monitoramento](Monitoramento.md) — métricas que disparam os gatilhos.
- [Segurança](Seguranca.md) — backup e checklist de produção.
