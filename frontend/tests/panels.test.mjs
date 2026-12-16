import assert from "node:assert/strict";
import test from "node:test";

import {
  buyItem, claimDaily, nextOnboardingStep, onboardingCanFinish,
  shipScore, sortFavoritesFirst, visibleModuleIds,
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
