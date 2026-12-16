import test from "node:test";
import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";

test("identidade aprovada usa artes versionadas, sem emoji coruja no hero/marca", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  assert.match(html, /assets\/sophia-identidade\.svg/);
  assert.doesNotMatch(html, /class="(?:owl|mascot)">🦉/);
  assert.match(css, /\.hero h1 span\{background:linear-gradient\(90deg,var\(--pink\),var\(--purple\),var\(--cyan\)\)/);
  assert.doesNotMatch(css, /\.hero h1 span\{color:#ffe45e\}/);
  for (const name of ["sophia-identidade.svg", "sophia-pagina-principal.svg", "sophia-painel-cargos.svg"]) {
    assert.ok((await stat(new URL(`../assets/${name}`, import.meta.url))).size > 1000, name);
  }
  assert.match(html, /R\$ 34,99/);
  assert.match(html, /R\$ 59,99/);
});

test("rodapé público só com versão semântica e build da pipeline, sem dado interno", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const pkg = JSON.parse(await readFile(new URL("../package.json", import.meta.url), "utf8"));
  assert.equal(pkg.version, "0.8.2");
  assert.match(html, /Sophia v0\.8\.2/);
  assert.match(html, /name="sophia-build"/);
  assert.doesNotMatch(html, /patch notes|run id|pipeline|develop|PR nº|gateway|homologa|dados internos/i);
});

test("referência aprovada navegável no DEV via ?demo=1 sinalizado", async () => {
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  assert.match(app, /get\("demo"\) === "1"/);
  assert.match(app, /state\.mode = "demo"/);
});
