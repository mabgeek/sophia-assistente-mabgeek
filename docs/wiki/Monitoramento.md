# Monitoramento

Guia completo: [Monitoramento](https://github.com/mabgeek/sophia-assistente-mabgeek/blob/develop/docs/monitoring.md).

- **Métricas:** `GET /metrics` no painel, formato Prometheus, só com a
  biblioteca padrão (requisições por método/rota/status com rota
  normalizada — sem IDs nem tokens nas séries —, duração e uptime).
  Proteção opcional por `SOPHIA_METRICS_TOKEN`; sem token, só rede
  interna.
- **Stack separada:** `docker-compose.monitoring.yml` com Prometheus,
  **Grafana** (dashboard “Sophia — visão geral” provisionado),
  Alertmanager e blackbox-exporter (healthcheck do painel e TCP dos
  bancos). Exportadores MongoDB/PostgreSQL são opcionais (profile `db`).
  Portas só em `127.0.0.1`; `GRAFANA_ADMIN_PASSWORD` só por ambiente.
- **Alertas básicos:** painel fora, probe de saúde falhando, erros 5xx
  acima de 5% e exportador fora. O Alertmanager não tem destino
  externo por padrão — configurar o receiver é tarefa de operação.

## Limites atuais

- O bot não expõe HTTP: saúde dele continua sendo presença no Discord,
  log e `!ping`.
- Teste real depende de subir a stack na VM com o painel rodando.
