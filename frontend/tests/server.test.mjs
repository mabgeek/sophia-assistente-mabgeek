// Aplicação front-end Node+TS: estático, 404 de asset e proxy p/ Python.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import http from "node:http";

let backend, front;
const FRONT = "http://127.0.0.1:18111";

before(async () => {
  backend = http.createServer((req, res) => {
    res.writeHead(401, { "content-type": "application/json" });
    res.end(JSON.stringify({ ok: false, path: req.url }));
  });
  await new Promise((r) => backend.listen(18101, r));
  front = spawn("node", ["dist/server/server.js"], {
    env: { ...process.env, PORT: "18111", SOPHIA_BACKEND_URL: "http://127.0.0.1:18101" },
    stdio: "ignore",
  });
  for (let i = 0; i < 50; i++) {
    try { if ((await fetch(FRONT + "/healthz")).ok) return; } catch {}
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error("front-end Node não subiu");
});
after(() => { front?.kill(); backend?.close(); });

test("healthz identifica a aplicação Node+TS", async () => {
  const body = await (await fetch(FRONT + "/healthz")).json();
  assert.equal(body.app, "sophia-frontend");
  assert.equal(body.runtime, "node-typescript");
});
test("serve a página principal", async () => {
  const res = await fetch(FRONT + "/");
  assert.equal(res.status, 200);
  assert.match(await res.text(), /Sophia/);
});
test("asset inexistente é 404, não HTML", async () => {
  assert.equal((await fetch(FRONT + "/nao-existe.js")).status, 404);
});
test("proxy /api vai para o back-end Python", async () => {
  const res = await fetch(FRONT + "/api/frontend/bootstrap");
  assert.equal(res.status, 401);
  assert.equal((await res.json()).path, "/api/frontend/bootstrap");
});
