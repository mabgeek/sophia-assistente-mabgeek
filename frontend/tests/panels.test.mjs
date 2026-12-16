import assert from "node:assert/strict";
import test from "node:test";

import {
  buyItem, claimDaily, nextOnboardingStep, normalizeFavoriteGuildIds,
  onboardingCanFinish, shipScore, sortFavoritesFirst,
  MVP_FEATURES, pollPercent, toggleFavoriteGuildId, userIdentity, validReminder,
  visibleModuleIds, voteSuggestion,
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

import {
  contractScopes, guildAccess, loginAction, visibleSubfunctions,
} from "../dist/app/panels.js";

test("login: OAuth real same-origin, demo simula, escopos só do contrato", () => {
  assert.deepEqual(contractScopes(["identify", "guilds", "email", "bot"]),
    ["identify", "guilds"]);
  assert.deepEqual(loginAction("public", null),
    { kind: "oauth", url: "/auth/discord/login", scopes: ["identify", "guilds"] });
  assert.equal(loginAction("public", { login_url: "https://evil.example/x" }).url,
    "/auth/discord/login");
  assert.equal(loginAction("demo", null).kind, "demo-authorize");
  assert.equal(loginAction("loading", null).kind, "wait");
});

test("perfil/permissões por servidor (dono, admin, gerenciar, membro)", () => {
  assert.equal(guildAccess({ owner: true, permissions: "0", can_manage: true }).profile, "Dono");
  assert.equal(guildAccess({ owner: false, permissions: "8", can_manage: true }).profile, "Administrador");
  assert.equal(guildAccess({ owner: false, permissions: "32", can_manage: true }).canManage, true);
  const member = guildAccess({ owner: false, permissions: "0", can_manage: false });
  assert.equal(member.profile, "Membro");
  assert.equal(member.canManage, false);
});

test("subfuncionalidades: escrita exige gestão, módulo pronto e sessão", () => {
  const ok = visibleSubfunctions("comunidade",
    { canManage: true, readOnly: false, demo: false, status: "implemented" });
  assert.ok(ok.every((s) => s.enabled));
  const member = visibleSubfunctions("comunidade",
    { canManage: false, readOnly: false, demo: false, status: "implemented" });
  assert.ok(member.filter((s) => s.write).every((s) => !s.enabled));
  const soon = visibleSubfunctions("moderacao",
    { canManage: true, readOnly: false, demo: false, status: "not_implemented" });
  assert.ok(soon.filter((s) => s.write).every((s) => !s.enabled && s.reason));
  assert.ok(soon.filter((s) => !s.write).every((s) => s.enabled));
  const ro = visibleSubfunctions("engajamento",
    { canManage: true, readOnly: true, demo: false, status: "implemented" });
  assert.ok(ro.filter((s) => s.write).every((s) => !s.enabled));
  const demo = visibleSubfunctions("moderacao",
    { canManage: false, readOnly: true, demo: true, status: "not_implemented" });
  assert.ok(demo.every((s) => s.enabled));
});

import { guildInitials, visibleServerNav } from "../dist/app/panels.js";

test("painel do servidor: seções, sem duplicar módulos, escrita por perfil", () => {
  const catalog = [
    { id: "visao-geral", status: "implemented" },
    { id: "plano", status: "implemented" },
    { id: "registros", status: "implemented" },
    { id: "engajamento", status: "implemented" },
    { id: "comunidade", status: "implemented" },
    { id: "seguranca", status: "implemented" },
    { id: "moderacao", status: "not_implemented" },
    { id: "suporte", status: "not_implemented" },
    { id: "conteudo", status: "not_implemented" },
    { id: "voz", status: "not_implemented" },
    { id: "conta", status: "implemented" },
  ];
  const nav = visibleServerNav({ canManage: true, readOnly: false, demo: false }, catalog);
  const labels = nav.flatMap((sec) => sec.items.map((i) => i.label));
  for (const label of ["Visão geral", "Premium para Servidores", "Registro de Auditoria",
    "Parceiros da Sophia", "Baú de Estrelas", "Comandos da Sophia",
    "Comandos por Prefixo", "Canais de Comandos", "Comandos Personalizados",
    "Mensagens de Entrada/Saída", "Autorole", "Contador de Membros", "Permissões"]) {
    assert.ok(labels.includes(label), label);
  }
  const moduleIds = nav.flatMap((sec) => sec.items.map((i) => i.moduleId).filter(Boolean));
  assert.equal(new Set(moduleIds).size, moduleIds.length);
  const byId = Object.fromEntries(nav.flatMap((sec) => sec.items.map((i) => [i.id, i])));
  assert.equal(byId["comandos-sophia"].enabled, true);
  assert.equal(byId["comandos-prefixo"].enabled, false); // sem back-end ainda
  assert.equal(byId["entrada-saida"].enabled, true);
  const member = visibleServerNav({ canManage: false, readOnly: false, demo: false }, catalog);
  const memberById = Object.fromEntries(member.flatMap((sec) => sec.items.map((i) => [i.id, i])));
  assert.equal(memberById["visao-geral"].enabled, true);
  assert.equal(memberById["autorole"].enabled, false);
  const demo = visibleServerNav({ canManage: false, readOnly: true, demo: true }, null);
  assert.ok(demo.flatMap((sec) => sec.items).every((i) => i.enabled));
});

test("iniciais do servidor para o cabeçalho sem ícone", () => {
  assert.equal(guildInitials("Pandemonium Capital"), "PC");
  assert.equal(guildInitials("MAB GEEK"), "MG");
  assert.equal(guildInitials("Sophia"), "S");
  assert.equal(guildInitials("  "), "🦉");
});

import { PREMIUM_PLANS, formatBrl, planAnnualTotal, planMonthlyPrice } from "../dist/app/panels.js";

test("premium: valores vigentes e anual -20% calculado", () => {
  const [basico, completo] = PREMIUM_PLANS;
  assert.equal(formatBrl(basico.monthlyBrl), "34,99");
  assert.equal(formatBrl(completo.monthlyBrl), "59,99");
  assert.equal(formatBrl(planMonthlyPrice(basico, "anual")), "27,99");
  assert.equal(formatBrl(planMonthlyPrice(completo, "anual")), "47,99");
  assert.equal(formatBrl(planAnnualTotal(basico)), "335,90");
  assert.equal(formatBrl(planAnnualTotal(completo)), "575,90");
  assert.equal(completo.recommended, true);
});

import { auditCsv, filterAudit, filterCommands, withinPlanLimit } from "../dist/app/panels.js";

test("auditoria filtra e exporta CSV; comandos buscam por categoria", () => {
  const rows = [
    { id: "1", occurred_at: "2026-12-16", actor_name: "Rebeca", action: "config.update", target: "#geral", module: "config", details: {} },
    { id: "2", occurred_at: "2026-12-16", actor_name: "AutoMod", action: "moderacao.ban", target: "@spam", module: "moderacao", details: {} },
  ];
  assert.equal(filterAudit(rows, "rebeca", "todos").length, 1);
  assert.equal(filterAudit(rows, "", "moderacao").length, 1);
  assert.match(auditCsv(rows), /"Rebeca","config\.update"/);
  assert.ok(filterCommands("ban", "Moderação").some((c) => c.name === "/ban"));
  assert.equal(filterCommands("", "Experiência").length, 2);
  assert.equal(withinPlanLimit(5, 5), false);
  assert.equal(withinPlanLimit(99, null), true);
});

test("identidade vem do bootstrap; demo consistente e sair volta ao demo", () => {
  const real = userIdentity({ display_name: "Ana Souza", global_name: "Ana", username: "ana.souza", avatar_url: "https://cdn.example/a.png" }, false);
  assert.equal(real.displayName, "Ana Souza");
  assert.equal(real.handle, "@ana.souza");
  assert.equal(real.avatarUrl, "https://cdn.example/a.png");
  assert.equal(real.initials, "AS");
  assert.equal(real.demo, false);
  const noAvatar = userIdentity({ display_name: "Bia", username: "bia", avatar_url: null }, false);
  assert.equal(noAvatar.avatarUrl, null);
  assert.equal(noAvatar.initials, "B");
  const demo = userIdentity(null, true);
  assert.equal(demo.demo, true);
  assert.equal(demo.handle, "@voce#0001");
  assert.equal(userIdentity({ display_name: "Ana", username: "ana", avatar_url: "x" }, true).demo, true);
});

test("mapa das 35 funcionalidades e lógica das telas novas", () => {
  assert.equal(MVP_FEATURES.length, 35);
  assert.equal(new Set(MVP_FEATURES.map((f) => f.name)).size, 35);
  assert.equal(pollPercent(1, 4), 25);
  assert.equal(pollPercent(3, 0), 0);
  assert.deepEqual(voteSuggestion({ votes: 2, voted: false }), { votes: 3, voted: true });
  assert.deepEqual(voteSuggestion({ votes: 0, voted: true }), { votes: 0, voted: false });
  assert.equal(validReminder("Live", "2027-01-10 20:00"), true);
  assert.equal(validReminder("Oi", "amanhã"), false);
});
