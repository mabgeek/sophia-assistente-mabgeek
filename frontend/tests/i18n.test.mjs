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
  assert.equal(translate("es-ES", "Recompensa diária"), "Recompensa diaria");
  assert.equal(
    translate("en-US", "Favoritar {name}", { name: "MAB GEEK" }),
    "Favorite MAB GEEK",
  );
  assert.equal(translate("en-US", "Texto sem tradução"), "Texto sem tradução");
});
