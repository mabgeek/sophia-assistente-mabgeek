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
