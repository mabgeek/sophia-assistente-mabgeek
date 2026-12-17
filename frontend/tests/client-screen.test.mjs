import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

// Regra do Sr. Cléo (2026-12-16): tela do cliente sem dado interno.
// Exceção honesta: banner de demonstração oculto, só aparece com ?demo=1.
test("tela do cliente sem dados internos do projeto", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  for (const forbidden of [/patch notes/i,/run id/i,/\bdevelop\b/,/\bbaseline\b/i,/PR nº/,/\bcommit\b/i,/pipeline/i,/homologa/i,/\bgateway\b/i]) assert.doesNotMatch(html, forbidden);
  assert.match(html, /id="demoBanner"[^>]*hidden/);
  assert.match(html, /assets\/sophia-hero-referencia\.svg/);
  assert.match(html, /Painel de controle/); assert.match(html, /R\$ 34,99/); assert.match(html, /R\$ 59,99/);
});
