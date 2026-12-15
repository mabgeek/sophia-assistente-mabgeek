"""Testes do monitoramento: /metrics Prometheus, sem rede/segredo real."""

from mabgeek_discord.panel import MetricsRegistry, PanelApp
from mabgeek_discord.panel.metrics import normalize_route


def make_app(**kwargs):
    # /metrics, /healthz e 404 não usam SSO/serviço: fakes mínimos bastam.
    return PanelApp(sso_service=object(), panel_service=object(), **kwargs)


def test_normalize_route_replaces_numeric_ids():
    assert normalize_route("/api/guilds/123456/config") == "/api/guilds/{id}/config"
    assert normalize_route("/") == "/"
    assert normalize_route("/healthz") == "/healthz"


def test_registry_render_prometheus_format():
    registry = MetricsRegistry(clock=lambda: 100.0)
    registry.record("GET", "/api/guilds/999", 200, 0.05)
    registry.record("GET", "/api/guilds/888", 200, 0.07)
    registry.record("PUT", "/api/guilds/999/config", 403, 0.01)
    text = registry.render()
    assert "sophia_panel_up 1" in text
    expected = 'sophia_http_requests_total{method="GET",route="/api/guilds/{id}",status="200"} 2'
    assert expected in text
    assert 'status="403"} 1' in text
    assert "sophia_http_request_duration_seconds_count" in text
    assert "999" not in text  # ID nunca vira label


def test_metrics_endpoint_counts_requests_but_not_itself():
    app = make_app()
    assert app.handle("GET", "/nao-existe").status == 404
    assert app.handle("GET", "/healthz").status == 200
    response = app.handle("GET", "/metrics")
    assert response.status == 200
    assert response.headers["Content-Type"].startswith("text/plain; version=0.0.4")
    assert 'route="/nao-existe",status="404"} 1' in response.body
    assert 'route="/metrics"' not in response.body
    assert 'route="/healthz"' not in response.body


def test_metrics_endpoint_requires_token_when_configured():
    app = make_app(metrics_token="token-de-teste")
    assert app.handle("GET", "/metrics").status == 401
    wrong = app.handle("GET", "/metrics", {"Authorization": "Bearer errado"})
    assert wrong.status == 401
    ok = app.handle("GET", "/metrics", {"Authorization": "Bearer token-de-teste"})
    assert ok.status == 200
    assert "sophia_panel_up 1" in ok.body
