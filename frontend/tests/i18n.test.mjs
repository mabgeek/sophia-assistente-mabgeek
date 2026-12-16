import assert from "node:assert/strict";
import test from "node:test";

import { EN, ES, translate } from "../dist/app/i18n.js";

test("dicionários EN e ES têm exatamente as mesmas chaves", () => {
  assert.deepEqual(Object.keys(EN).sort(), Object.keys(ES).sort());
  assert.ok(Object.keys(EN).length > 100);
});

test("translate traduz telas novas, interpola e usa fallback PT-BR", () => {
  assert.equal(translate("pt-BR", "Painel de controle"), "Painel de controle");
  assert.equal(translate("en-US", "Painel de controle"), "Control panel");
  assert.equal(translate("es-ES", "Painel de controle"), "Panel de control");
  assert.equal(translate("en-US", "Escolha um servidor"), "Choose a server");
  // Botão do canto superior: login é com conta do Discord, só SSO.
  assert.equal(translate("pt-BR", "Entrar com Discord"), "Entrar com Discord");
  assert.equal(translate("en-US", "Entrar com Discord"), "Login with Discord");
  assert.equal(translate("es-ES", "Entrar com Discord"), "Iniciar sesión con Discord");
  assert.equal(translate("es-ES", "Recompensa diária"), "Recompensa diaria");
  assert.equal(
    translate("en-US", "Favoritar {name}", { name: "MAB GEEK" }),
    "Favorite MAB GEEK",
  );
  assert.equal(translate("en-US", "Texto sem tradução"), "Texto sem tradução");
});

test("página principal não anuncia métricas fictícias (.hero-stats removido)", async () => {
  const { readFile } = await import("node:fs/promises");
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  for (const fake of ["hero-stats", "12.500+", "3,6M+", "99,9%"]) {
    assert.ok(!html.includes(fake), `index.html sem ${fake}`);
    assert.ok(!css.includes(fake), `styles.css sem ${fake}`);
  }
  assert.ok(!("Servidores ativos" in EN));
  assert.ok(!("Servidores ativos" in ES));
});
