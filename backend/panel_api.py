"""API mínima do painel da Sophia (somente biblioteca padrão do Python).

Serve o front-end estático de ``frontend/`` e expõe endpoints JSON usados
pelas telas, com persistência em arquivo JSON local. É a entrega funcional
para teste: sem dependências, roda com ``python3 backend/panel_api.py``.

Endpoints:
    GET  /api/health                 -> {"status": "ok"}
    GET  /api/state                  -> estado salvo do painel
    PUT  /api/state/<chave>          -> salva uma chave (roles, tickets, welcome, toggles)
    POST /api/tickets                -> abre ticket {"title": "..."}
    POST /api/auth/discord/callback  -> troca o code do OAuth2 por sessão
                                        (requer DISCORD_CLIENT_ID/SECRET no ambiente;
                                        sem eles responde 501 com instruções)

Segredos nunca ficam no código: Client ID/Secret e token vêm de variáveis
de ambiente. Veja docs/frontend-telas-sophia.md.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"
STATE_FILE = Path(os.environ.get("SOPHIA_STATE_FILE", ROOT / "backend" / "panel-state.json"))
ALLOWED_KEYS = {"roles", "tickets", "welcome", "toggles", "module", "guild"}


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def set_key(key: str, value) -> dict:
    if key not in ALLOWED_KEYS:
        raise KeyError(key)
    state = load_state()
    state[key] = value
    save_state(state)
    return state


def add_ticket(title: str) -> dict:
    title = (title or "").strip()
    if not title:
        raise ValueError("title é obrigatório")
    state = load_state()
    tickets = state.get("tickets", [])
    tickets.insert(0, {"title": title, "status": "Aberto"})
    state["tickets"] = tickets
    save_state(state)
    return state


def is_write_allowed(client_host: str, token_header: str | None) -> bool:
    """Escritas só de loopback ou com o token de demonstração configurado.

    Esta API é apoio do protótipo; a API real é a existente em
    src/mabgeek_discord (SSO Discord + CSRF + RBAC), por guild_id.
    """
    expected = os.environ.get("SOPHIA_PANEL_TOKEN", "")
    if expected and token_header == expected:
        return True
    return client_host in {"127.0.0.1", "::1", "localhost"}


def exchange_discord_code(code: str, redirect_uri: str) -> dict:
    """Troca o code do OAuth2 do Discord por token + perfil do usuário."""
    client_id = os.environ.get("DISCORD_CLIENT_ID", "")
    client_secret = os.environ.get("DISCORD_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise RuntimeError(
            "Configure DISCORD_CLIENT_ID e DISCORD_CLIENT_SECRET no ambiente "
            "para ativar o login real via SSO do Discord."
        )
    data = urllib.parse.urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
    }).encode()
    req = urllib.request.Request(
        "https://discord.com/api/oauth2/token", data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        token = json.loads(resp.read())
    req = urllib.request.Request(
        "https://discord.com/api/users/@me",
        headers={"Authorization": f"Bearer {token['access_token']}"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        user = json.loads(resp.read())
    return {"user": {"id": user["id"], "name": user.get("global_name") or user["username"]}}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw or b"{}")

    def do_GET(self):
        if self.path == "/api/health":
            return self._json({"status": "ok", "service": "sophia-panel"})
        if self.path == "/api/state":
            return self._json(load_state())
        if self.path.startswith("/api/"):
            return self._json({"error": "rota não encontrada"}, 404)
        return super().do_GET()

    def do_PUT(self):
        if not is_write_allowed(self.client_address[0], self.headers.get("X-Sophia-Panel-Token")):
            return self._json({"error": "escrita permitida apenas localmente ou com token"}, 403)
        if self.path.startswith("/api/state/"):
            key = self.path.removeprefix("/api/state/")
            try:
                return self._json(set_key(key, self._body().get("value")))
            except KeyError:
                return self._json({"error": f"chave não permitida: {key}"}, 400)
        return self._json({"error": "rota não encontrada"}, 404)

    def do_POST(self):
        if not is_write_allowed(self.client_address[0], self.headers.get("X-Sophia-Panel-Token")):
            return self._json({"error": "escrita permitida apenas localmente ou com token"}, 403)
        try:
            if self.path == "/api/tickets":
                return self._json(add_ticket(self._body().get("title", "")), 201)
            if self.path == "/api/auth/discord/callback":
                body = self._body()
                return self._json(exchange_discord_code(body.get("code", ""), body.get("redirect_uri", "")))
        except ValueError as exc:
            return self._json({"error": str(exc)}, 400)
        except RuntimeError as exc:
            return self._json({"error": str(exc)}, 501)
        return self._json({"error": "rota não encontrada"}, 404)

    def log_message(self, fmt, *args):  # mantém o terminal limpo
        pass


def main():
    port = int(os.environ.get("PORT", "8080"))
    host = os.environ.get("HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Sophia painel em http://{host}:{port} (API em /api/health) — modo demonstração")
    server.serve_forever()


if __name__ == "__main__":
    main()
