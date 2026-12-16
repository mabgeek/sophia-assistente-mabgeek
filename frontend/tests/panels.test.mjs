import assert from "node:assert/strict";
import test from "node:test";

import {
  buyItem, claimDaily, nextOnboardingStep, normalizeFavoriteGuildIds,
  onboardingCanFinish, shipScore, sortFavoritesFirst,
  toggleFavoriteGuildId, visibleModuleIds,
} from "../dist/app/panels.js";

test("lojinha debita Estrelas e bloqueia duplicado/sem saldo", () => {
  const ok = buyItem(850, [], "ins-coruja");
  assert.equal(ok.ok, true);
  assert.equal(ok.balance, 700);
  assert.equal(buyItem(850, ["ins-coruja"], "ins-coruja").ok, false);
  assert.equal(buyItem(10, [], "ins-coruja").ok, false);
});

test("recompensa diária só uma vez", () => {
  assert.equal(claimDaily(100, false).balance, 300);
  assert.equal(claimDaily(300, true).balance, 300);
});

test("ship é determinístico e respeita valor editado", () => {
  assert.equal(shipScore("Ana", "Bia"), shipScore("bia", "ana"));
  assert.equal(shipScore("Ana", "Bia", { "ana+bia": 100 }), 100);
});

test("onboarding exige regras e avança etapas", () => {
  assert.equal(onboardingCanFinish(false), false);
  assert.equal(onboardingCanFinish(true), true);
  assert.equal(nextOnboardingStep("convite"), "contas");
  assert.equal(nextOnboardingStep("boas-vindas"), "boas-vindas");
});

test("menu filtra por acesso e marca em breve pelo catálogo", () => {
  const catalog = [
    { id: "visao-geral", status: "implemented" },
    { id: "moderacao", status: "not_implemented" },
    { id: "conta", status: "implemented" },
  ];
  assert.deepEqual(
    visibleModuleIds(["visao-geral", "moderacao", "conta"], catalog, true),
    [
      { id: "visao-geral", comingSoon: false },
      { id: "moderacao", comingSoon: true },
      { id: "conta", comingSoon: false },
    ],
  );
  assert.deepEqual(
    visibleModuleIds(["visao-geral", "moderacao", "conta"], catalog, false)
      .map((m) => m.id),
    ["visao-geral", "conta"],
  );
});

test("favoritos vêm primeiro na escolha de servidores", () => {
  const guilds = [{ id: "a" }, { id: "b" }, { id: "c" }];
  assert.deepEqual(
    sortFavoritesFirst(guilds, new Set(["c"])).map((g) => g.id),
    ["c", "a", "b"],
  );
});

test("favoritos: alternar, deduplicar, limpar e respeitar limite do contrato", () => {
  assert.deepEqual(toggleFavoriteGuildId([], "111"), ["111"]);
  assert.deepEqual(toggleFavoriteGuildId(["111", "222"], "111"), ["222"]);
  assert.deepEqual(toggleFavoriteGuildId(["111"], "111"), []);
  assert.deepEqual(normalizeFavoriteGuildIds(["1", "1", "", null, 2, "3"]), ["1", "3"]);
  assert.deepEqual(normalizeFavoriteGuildIds(undefined), []);
  const many = Array.from({ length: 150 }, (_, i) => String(i));
  assert.equal(normalizeFavoriteGuildIds(many).length, 100);
  assert.equal(toggleFavoriteGuildId(many.slice(0, 100), "novo").length, 100);
});

test("menu sem catálogo mantém filtro de acesso; catálogo vazio esconde módulos", () => {
  assert.deepEqual(
    visibleModuleIds(["visao-geral", "moderacao"], null, false).map((m) => m.id),
    ["visao-geral"],
  );
  assert.deepEqual(visibleModuleIds(["conta"], [], true), []);
});
