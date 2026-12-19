# Ambientes e URLs

Fonte única das URLs dos ambientes da Sophia:
[`docs/ambientes-urls.md`](../ambientes-urls.md) — tabela completa
dev/tst/hml/produção blue/green, front e back separados (PR nº 41),
responsáveis e estado honesto de cada URL.

Resumo em 2026-12-16:

- **Dev**: sem URL pública, execução local da `develop`
  (front: Rebeca; back: Dohko).
- **Tst**: ainda sem URL no ar; URL pública requerida pelo
  Sr. Cléo para os QAs, a publicar após o bootstrap do Paulo
  (definitiva planejada `https://dash-tst.sophia.com.br`);
  promoção dev -> hml direto até tst subir.
- **Homologação**: ainda **sem URL no ar** — EC2 criada, bootstrap
  Docker/Caddy com o Paulo; URL nativa **a publicar** no documento,
  definitiva planejada `https://dash-hml.sophia.com.br`.
- **Produção blue/green**: desligada até GMUD aprovado e aprovações de Michel (negócios) e Sr. Cléo (soluções) para PRD; URL
  planejada `https://dash.sophia.com.br`, domínio a solucionar
  esta semana.

Nenhuma URL é considerada ativa enquanto o documento não marcar
**no ar** com validação feita. Esteiras e gates:
[Pipelines e ambientes](Pipelines-e-ambientes.md).

## Ambientes, custo e separação de camadas (2026-12-19)

Decisões de infraestrutura registradas a pedido do Paulo, após aviso ao
Sr. Cléo, Nones e Michel no canal oficial de atendimentos.

### Cinco ambientes sem custo adicional relevante

DEV, TST, HML, PRD-BLUE e PRD-GREEN rodam como ambientes isolados na
mesma EC2 Sophia, atrás do mesmo ALB. Criar os cinco não gera custo
adicional relevante: o custo fixo continua sendo EC2 + ALB + disco + IP,
independentemente do número de ambientes lógicos.

O limite é capacidade: a instância atual (t3.small, 2 vCPU/2 GiB) com
painel + bot + PostgreSQL + MongoDB por ambiente aperta a memória.
Mitigações sem custo novo:

- bancos com bases separadas por ambiente;
- PRD-GREEN parado fora da janela de deploy blue/green, subindo só na
  troca de versão;
- escalar o tamanho da instância somente com medição de saturação,
  nunca por precaução.

### Separação de camadas

Front-end, back-end/API, bancos de dados e bot são serviços/containers
distintos por ambiente, com rede e credenciais próprias. Banco com base
e usuário separados por ambiente; nunca compartilhar credencial entre
PRD e DEV.

Separação física é etapa posterior: com cliente pagante em PRD, tirar
primeiro o banco de PRD da EC2 e isolar o bot principal; front e back
podem seguir juntos atrás do ALB por mais tempo. Não adotar uma EC2 por
camada/ambiente nesta fase — multiplica custo e operação sem ganho
proporcional.

### Gates do PRD-BLUE antes de URL para cliente

- GMUD aprovada + aprovação do Michel;
- baseline aprovada por Dohko (back-end) e Rebeca (front-end),
  aprovadores de integridade do DEV definidos pelo Sr. Cléo em
  2026-12-19 — sem aprovação deles, nenhuma pipeline de mudança de
  build/baseline roda;
- domínio/HTTPS definitivo `dash.sophia.com.br`;
- app/token próprios do bot principal.

### Canal oficial de atendimentos

Todos os atendimentos de infraestrutura são feitos no canal
`#atendimentos-devops` do Slack (renomeado em 2026-12-19, mesmo ID
`C0CTFFAC15Z`), cada um com OS no template
`os-atendimento-yyyy-mm-dd-hh-mm-ss-several`, onde `several` é a
criticidade: `normal`, `médio` ou `alto`.
