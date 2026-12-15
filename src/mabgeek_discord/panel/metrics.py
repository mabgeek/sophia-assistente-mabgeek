"""Métricas do painel em formato Prometheus (texto), só com a stdlib.

Sem dependência nova: um registro em memória, seguro para threads, que conta
requisições HTTP por método/rota/status e soma durações. A rota é normalizada
(IDs numéricos viram ``{id}``) para não explodir a cardinalidade das séries.
Nenhum dado pessoal, token ou corpo de requisição entra nas métricas — só
contagens. Guia de operação: ``docs/monitoring.md``.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable


def normalize_route(path: str) -> str:
    """Troca segmentos numéricos (snowflakes/IDs) por ``{id}``."""
    parts = [part for part in path.split("/") if part]
    normalized = ["{id}" if part.isdigit() else part for part in parts]
    return "/" + "/".join(normalized) if normalized else "/"


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class MetricsRegistry:
    """Contadores do painel, renderizados no formato de exposição Prometheus."""

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._started_at = clock()
        self._lock = threading.Lock()
        # (método, rota, status) -> total de requisições
        self._requests: dict[tuple[str, str, int], int] = {}
        # (método, rota) -> (soma de segundos, total)
        self._durations: dict[tuple[str, str], tuple[float, int]] = {}

    def record(self, method: str, path: str, status: int, duration_seconds: float) -> None:
        route = normalize_route(path)
        method = method.upper()
        with self._lock:
            key = (method, route, int(status))
            self._requests[key] = self._requests.get(key, 0) + 1
            total, count = self._durations.get((method, route), (0.0, 0))
            self._durations[(method, route)] = (total + max(duration_seconds, 0.0), count + 1)

    def snapshot(self) -> dict[str, object]:
        """Resumo p/ dashboard do time (contagens, sem dado pessoal)."""
        with self._lock:
            requests = dict(self._requests)
        total = sum(requests.values())
        errors = sum(n for (_m, _r, status), n in requests.items() if status >= 500)
        return {
            "up": True,
            "uptime_seconds": round(max(self._clock() - self._started_at, 0.0), 3),
            "requests_total": total,
            "errors_5xx_total": errors,
        }

    def render(self) -> str:
        """Texto Prometheus (``text/plain; version=0.0.4``)."""
        uptime = max(self._clock() - self._started_at, 0.0)
        with self._lock:
            requests = dict(self._requests)
            durations = dict(self._durations)
        lines = [
            "# HELP sophia_panel_up Painel da Sophia respondendo (1 = sim).",
            "# TYPE sophia_panel_up gauge",
            "sophia_panel_up 1",
            "# HELP sophia_panel_uptime_seconds Segundos desde a subida do painel.",
            "# TYPE sophia_panel_uptime_seconds gauge",
            f"sophia_panel_uptime_seconds {uptime:.3f}",
            "# HELP sophia_http_requests_total Requisições HTTP do painel.",
            "# TYPE sophia_http_requests_total counter",
        ]
        for (method, route, status), total in sorted(requests.items()):
            lines.append(
                "sophia_http_requests_total{"
                f'method="{_escape_label(method)}",route="{_escape_label(route)}",'
                f'status="{status}"}} {total}'
            )
        lines += [
            "# HELP sophia_http_request_duration_seconds Duração das requisições HTTP.",
            "# TYPE sophia_http_request_duration_seconds summary",
        ]
        for (method, route), (total_seconds, count) in sorted(durations.items()):
            labels = f'method="{_escape_label(method)}",route="{_escape_label(route)}"'
            lines.append(
                f"sophia_http_request_duration_seconds_sum{{{labels}}} {total_seconds:.6f}"
            )
            lines.append(f"sophia_http_request_duration_seconds_count{{{labels}}} {count}")
        return "\n".join(lines) + "\n"
