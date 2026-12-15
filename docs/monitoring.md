# Monitoramento da Sophia (Prometheus + Grafana)

Como saber, sem olhar terminal, se o painel está de pé, quantas requisições
ele recebe, se os bancos respondem e quando algo cai. Stack: **Prometheus**
(coleta e alertas), **Grafana** (dashboards), **Alertmanager** (destino dos
alertas) e **blackbox-exporter** (healthchecks externos), num compose
separado: [`docker-compose.monitoring.yml`](../docker-compose.monitoring.yml).

> O bot do Discord não expõe HTTP: a saúde dele continua sendo presença
> verde no Discord, log do processo e `!ping` (ver [API](api.md), seção de
> saúde/online). O monitoramento cobre painel e bancos; o painel fora do ar
> costuma indicar VM/processo parado, que também derruba o bot.

## O que é coletado

| Fonte | Como | Métricas principais |
|---|---|---|
| Painel | `GET /metrics` (formato Prometheus, stdlib, sem dependência nova) | `sophia_panel_up`, `sophia_panel_uptime_seconds`, `sophia_http_requests_total{method,route,status}`, `sophia_http_request_duration_seconds` |
| Painel (saúde) | blackbox probe em `/healthz` | `probe_success`, `probe_duration_seconds` |
| MongoDB/PostgreSQL (saúde) | blackbox probe TCP (27017/5432) | `probe_success` por `service` |
| MongoDB/PostgreSQL (detalhe) | exportadores opcionais (profile `db`) | métricas próprias de cada exportador |

Nas métricas do painel, IDs numéricos da rota viram `{id}`
(`/api/guilds/{id}/config`): nenhum ID de servidor/usuário, token ou corpo
de requisição entra nas séries. `/metrics` e `/healthz` não se contam.

### Token do `/metrics` (opcional, recomendado fora da rede interna)

Sem configuração, `/metrics` responde sem autenticação — aceitável só com o
painel em rede interna/`127.0.0.1`. Para exigir token:

1. No ambiente do **painel**: `SOPHIA_METRICS_TOKEN=<valor forte>` e
   reinicie o painel. Sem `Authorization: Bearer <valor>`, a resposta é 401.
2. No Prometheus, descomente o bloco `authorization` do job `sophia-panel`
   em [`deploy/monitoring/prometheus.yml`](../deploy/monitoring/prometheus.yml)
   e monte o token como arquivo (`credentials_file`) — nunca cole o valor
   num arquivo versionado.

## Subir o monitoramento

Pré-requisito: Docker + Compose na VM (o mesmo do guia de Docker/VM) e o
painel respondendo em `http://localhost:8000/healthz` — rodando em terminal,
systemd ou pelo compose principal, tanto faz: a coleta é pelo host
(`host.docker.internal:8000`).

```bash
cd ~/sophia-assistente-mabgeek
git checkout develop && git pull
export GRAFANA_ADMIN_PASSWORD='defina-uma-senha-forte'   # só no ambiente
docker compose -f docker-compose.monitoring.yml up -d
docker compose -f docker-compose.monitoring.yml ps
```

A senha do Grafana é obrigatória por ambiente (`GRAFANA_ADMIN_PASSWORD`;
usuário padrão `admin`, trocável com `GRAFANA_ADMIN_USER`). Nada de senha em
arquivo do repositório. Se preferir um `.env` local ao lado do compose,
ele fica fora do Git (`.gitignore`) — confira antes de commitar qualquer coisa.

Portas publicadas **só em `127.0.0.1`** da VM:

| Serviço | Endereço na VM | Para quê |
|---|---|---|
| Grafana | `http://127.0.0.1:3000` | dashboards |
| Prometheus | `http://127.0.0.1:9090` | alvos, consultas, alertas |
| Alertmanager | `http://127.0.0.1:9093` | alertas ativos/silêncios |

Do Windows, acesse por túnel SSH (sem abrir porta no VirtualBox):

```powershell
ssh -p 2222 -L 3000:127.0.0.1:3000 vagrant@127.0.0.1
# depois abra http://localhost:3000 no navegador
```

### Exportadores dos bancos (opcional)

Com MongoDB/PostgreSQL no ar e as URIs no ambiente:

```bash
export SOPHIA_MONGODB_URI='mongodb://host.docker.internal:27017'
export SOPHIA_POSTGRES_EXPORTER_DSN='postgresql://usuario:senha@host.docker.internal:5432/sophia?sslmode=disable'
docker compose -f docker-compose.monitoring.yml --profile db up -d
```

Sem o profile `db`, os jobs `mongodb-exporter`/`postgres-exporter` aparecem
como *down* no Prometheus e disparam `SophiaExporterDown` — comente esses
dois jobs em `prometheus.yml` se não for usar os exportadores. Os probes TCP
de saúde dos bancos funcionam sem exportador.

### Painel e monitoramento na mesma rede Docker

Se o painel subir pelo `docker-compose.yml` principal e você quiser coleta
pela rede interna (sem passar pelo host), junte os dois composes na mesma
rede e troque os alvos em `prometheus.yml`: `host.docker.internal:8000` →
`panel:8000` (e o probe para `http://panel:8000/healthz`). Bancos viram
`mongodb:27017`/`postgres:5432`. O padrão pelo host funciona nos dois
cenários sem edição, por isso é o padrão.

## Grafana: dashboard provisionado

Ao subir, o Grafana já vem com a fonte **Prometheus** e o dashboard
**Sophia — visão geral** (pasta *Sophia*), provisionados de
[`deploy/monitoring/grafana/`](../deploy/monitoring/grafana/): painel
coletável, healthchecks, uptime, exportadores, requisições/s por rota e
status, erros 5xx/s, latência média e duração dos probes. Edições feitas na
interface são permitidas, mas o arquivo versionado é a referência: mudou o
dashboard de verdade, exporte o JSON de volta para o repositório no mesmo PR.

## Alertas

Regras em
[`deploy/monitoring/alert.rules.yml`](../deploy/monitoring/alert.rules.yml):

| Alerta | Dispara quando | Severidade |
|---|---|---|
| `SophiaPanelDown` | `/metrics` sem coleta por 1 min | critical |
| `SophiaHealthProbeFailed` | probe do painel ou de um banco falhando por 1 min | critical |
| `SophiaHttpErrorsHigh` | > 5% das requisições do painel são 5xx por 5 min | warning |
| `SophiaExporterDown` | exportador de banco sem coleta por 5 min | warning |

Por padrão o Alertmanager **não envia para fora**: os alertas ficam visíveis
em `http://127.0.0.1:9093` e no Prometheus/Grafana. Para avisar no
Slack/e-mail/webhook, configure um receiver em
[`deploy/monitoring/alertmanager.yml`](../deploy/monitoring/alertmanager.yml)
com a URL/segredo vindo de arquivo ou ambiente — nunca commitado.

## Operação do dia a dia

```bash
# estado e logs
docker compose -f docker-compose.monitoring.yml ps
docker compose -f docker-compose.monitoring.yml logs -f prometheus grafana

# atualizar (depois do git pull)
docker compose -f docker-compose.monitoring.yml up -d

# parar (mantém os dados nos volumes)
docker compose -f docker-compose.monitoring.yml down

# parar e apagar histórico/dashboards locais (irreversível)
docker compose -f docker-compose.monitoring.yml down -v
```

Retenção do Prometheus: 30 dias por padrão (`PROMETHEUS_RETENTION=15d` etc.).
Portas trocáveis por ambiente: `GRAFANA_PORT`, `PROMETHEUS_PORT`,
`ALERTMANAGER_PORT` (continuam só em `127.0.0.1`).

## Troubleshooting

| Sintoma | Causa provável / o que olhar |
|---|---|
| Alvo `sophia-panel` *down* | Painel parado ou fora da porta 8000: `curl http://127.0.0.1:8000/healthz` na VM. Com `SOPHIA_METRICS_TOKEN` ligado e Prometheus sem o bloco `authorization`, a coleta recebe 401. |
| Probe do painel falhando, `/metrics` ok | `/healthz` não responde 200 — painel subindo ou travado; veja o log do painel. |
| Probe de banco falhando | Banco parado ou porta diferente da padrão: ajuste os alvos TCP em `prometheus.yml`. |
| Grafana não sobe | `GRAFANA_ADMIN_PASSWORD` não definida no ambiente do compose. |
| Dashboard vazio | Prometheus sem coleta ainda (espere ~1 min) ou fonte de dados: confira *Status → Targets* no Prometheus. |
| `SophiaExporterDown` sempre ativo | Profile `db` desligado: suba com `--profile db` ou comente os jobs dos exportadores. |
| Nada abre do Windows | As portas são só da VM (`127.0.0.1`): use o túnel SSH acima. |

## Limitações

- Métricas do painel são em memória: reiniciar o painel zera os contadores
  (o Prometheus trata isso como *counter reset*, normal).
- Sem monitoramento do processo do bot (sem HTTP): presença/log/`!ping`.
- Alertmanager sem destino externo por padrão; configurar o canal da equipe
  é passo de operação, com segredo fora do Git.
- Teste real depende de subir a stack na VM com o painel no ar.
