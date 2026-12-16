import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

// Regra do Sr. Cléo (2026-12-16): a tela do cliente não exibe dado
// interno/operacional do projeto — breadcrumb de pipeline, patch notes,
// run IDs, branch/baseline e banner de demonstração ficam só nos
// documentos internos, nunca no index.html em nenhum ambiente.
test("tela do cliente sem dados internos do projeto", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  for (const forbidden of [
    /demoBanner/, /demo-banner/, /Modo demonstração/,
    /patch notes/i, /run id/i, /\bdevelop\b/, /\bbaseline\b/i,
    /PR nº/, /\bcommit\b/i, /pipeline/i, /homologa/i, /\bgateway\b/i,
  ]) {
    assert.doesNotMatch(html, forbidden);
  }
  assert.doesNotMatch(app, /demoBanner/);
  // Identidade e telas aprovadas preservadas.
  assert.match(html, /assets\/sophia-identidade\.svg/);
  assert.match(html, /Painel de controle/);
  assert.match(html, /R\$ 34,99/);
  assert.match(html, /R\$ 59,99/);
});
