// Aplicação front-end da Sophia: Node.js + TypeScript.
//
// Decisão do Dohko (2026-12-16): em DEV são 2 aplicações separadas —
// front-end Node.js + TypeScript (esta) e back-end Python (painel/bot).
// Esta aplicação serve o estático compilado (index.html, styles.css,
// assets/, dist/app/) e faz proxy same-origin de /api/ e /auth/ para o
// back-end Python (SOPHIA_BACKEND_URL), preservando cookie de sessão e
// CSRF. Sem dependência de runtime: só a stdlib do Node.
declare const require: (name: string) => any;
declare const process: { env: Record<string, string | undefined> };
declare const __dirname: string;

const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");

const PORT = Number(process.env.PORT || 8080);
const BACKEND = (process.env.SOPHIA_BACKEND_URL || "http://127.0.0.1:8101").replace(/\/$/, "");
const ROOT = path.resolve(__dirname, "..", ".."); // frontend/

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
};

function proxy(req: any, res: any): void {
  const target = new URL(BACKEND + req.url);
  const headers = { ...req.headers, host: target.host };
  const upstream = http.request(
    {
      protocol: target.protocol,
      hostname: target.hostname,
      port: target.port,
      path: target.pathname + target.search,
      method: req.method,
      headers,
    },
    (up: any) => {
      res.writeHead(up.statusCode || 502, up.headers);
      up.pipe(res);
    },
  );
  upstream.on("error", () => {
    if (!res.headersSent) {
      res.writeHead(502, { "content-type": "application/json; charset=utf-8" });
    }
    res.end(JSON.stringify({ ok: false, error: "backend_unavailable" }));
  });
  req.pipe(upstream);
}

function serveStatic(req: any, res: any, pathname: string): void {
  const rel = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
  const file = path.resolve(ROOT, rel);
  if (!file.startsWith(ROOT + path.sep) && file !== ROOT) {
    res.writeHead(403).end("Forbidden");
    return;
  }
  fs.readFile(file, (err: any, data: any) => {
    if (err) {
      // Asset inexistente é 404 (nunca HTML disfarçado); rota de tela
      // sem extensão cai no index (SPA).
      if (path.extname(rel)) {
        res.writeHead(404, { "content-type": "text/plain; charset=utf-8" }).end("Not found");
      } else {
        fs.readFile(path.join(ROOT, "index.html"), (e2: any, index: any) => {
          if (e2) res.writeHead(404).end("Not found");
          else res.writeHead(200, { "content-type": MIME[".html"] }).end(index);
        });
      }
      return;
    }
    res.writeHead(200, {
      "content-type": MIME[path.extname(file)] || "application/octet-stream",
      "x-content-type-options": "nosniff",
      "cache-control": rel === "index.html" || rel.endsWith(".css") || rel.endsWith(".js") ? "no-cache" : "public, max-age=300",
    });
    res.end(req.method === "HEAD" ? undefined : data);
  });
}

const server = http.createServer((req: any, res: any) => {
  const pathname = new URL(req.url || "/", "http://localhost").pathname;
  if (pathname === "/healthz") {
    res.writeHead(200, { "content-type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ ok: true, app: "sophia-frontend", runtime: "node-typescript" }));
    return;
  }
  if (pathname.startsWith("/api/") || pathname.startsWith("/auth/")) {
    proxy(req, res);
    return;
  }
  serveStatic(req, res, decodeURIComponent(pathname));
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`sophia-frontend (Node+TS) em :${PORT} -> backend ${BACKEND}`);
});
