import assert from "node:assert/strict";
import test from "node:test";

import {
  authErrorMessage, buyItem, claimDaily, nextOnboardingStep, normalizeFavoriteGuildIds,
  parseUiPreferencesCookie, uiPreferencesCookie,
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
  contractScopes, guildAccess, inviteUrl, loginAction, visibleSubfunctions,
} from "../dist/app/panels.js";

test("login: OAuth real same-origin, demo simula, escopos só do contrato", () => {
  assert.deepEqual(contractScopes(["identify", "guilds", "email", "bot"]),
    ["identify", "guilds"]);
  // Fail-closed: sem auth.configured do back-end, nunca redireciona
  // (evita Discord com client_id placeholder / formulário inválido).
  assert.equal(loginAction("public", null).kind, "unavailable");
  assert.equal(loginAction("public", { login_url: "/auth/discord/login" }).kind, "unavailable");
  assert.equal(loginAction("public", { configured: false, login_url: "/auth/discord/login" }).kind, "unavailable");
  assert.equal(loginAction("public", { configured: true, login_url: "https://evil.example/x" }).kind, "unavailable");
  assert.deepEqual(loginAction("public", { configured: true, login_url: "/auth/discord/login" }),
    { kind: "oauth", url: "/auth/discord/login", scopes: ["identify", "guilds"] });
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

import {
  COMMAND_CATALOG, COMMAND_CATEGORIES, commandSynonymsWithPrefix,
  commandToggleAccess, commandToggleKey, groupCommandsByCategory,
} from "../dist/app/panels.js";

test("catálogo detalhado: referências, categorias, sinônimos e Bolso", () => {
  const names = COMMAND_CATALOG.map((c) => c.name);
  for (const name of [
    "/sophia info", "/sophia ping", "/sophia clusters", "/sophia nerd",
    "/sophia apelo", "/sophia convidar", "/webhook enviar simples",
    "/webhook enviar json", "/webhook repostar", "/webhook editar json",
    "/user avatar", "/user banner", "/user info",
    "/expressions sticker add", "/expressions sticker remove",
    "/expressions emoji add", "/expressions emoji remove",
    "/servidor icone", "/servidor banner", "/servidor splash",
    "/servidor info", "/servidor cargo info", "/servidor canal info",
    "/emoji info", "/convite info", "/verificarmensagem url",
    "/verificarmensagem arquivo", "/notificarmensagem",
    "Ver avatar", "Ver informações", "Ver perfil",
    "Ver figurinha da mensagem", "Salvar Mensagem (Enviar Aqui)",
    "Salvar Mensagem (Enviar na DM)", "Transformar Menções em IDs",
    "/baninfo", "/painel", "/limpar", "/modlog", "/ban", "/kick",
    "/warn", "/mute", "/unban", "/unmute", "/unwarn", "/warnlist", "/lock",
  ]) assert.ok(names.includes(name), name);
  const moderation = COMMAND_CATALOG.filter((c) => c.category === "Moderação");
  assert.deepEqual(moderation.map((c) => c.name), [
    "/baninfo", "/painel", "/limpar", "/modlog", "/ban", "/kick",
    "/warn", "/mute", "/unban", "/unmute", "/unwarn", "/warnlist", "/lock",
  ]);
  assert.equal(COMMAND_CATALOG.find((c) => c.name === "/painel").pocket, true);
  assert.deepEqual(
    commandSynonymsWithPrefix(COMMAND_CATALOG.find((c) => c.name === "/ban"), "s!"),
    ["s!ban", "s!banir", "s!hackban", "s!forceban"]);
  assert.ok(filterCommands("desbanir", "Moderação").some((c) => c.name === "/unban"));
  assert.ok(filterCommands("trancar", "Moderação").some((c) => c.name === "/lock"));
  const fun = COMMAND_CATALOG.filter((c) => c.category === "Diversão");
  assert.deepEqual(fun.map((c) => c.name), [
    "/evento entrar", "/evento stats", "/evento inventario", "/evento rank",
    "/evento sair", "/evento boost", "/dancadascadeiras", "/ship", "/rolar",
    "/girarmoeda", "/oraculo", "/cancelar", "/jogosvorazes", "/invocar",
    "/jankenpon", "/avaliar waifu", "/avaliar husbando", "/texto maiusculo",
    "/texto minusculo", "/texto zombar", "/texto qualidade",
  ]);
  assert.equal(COMMAND_CATALOG.find((c) => c.name === "/ship").pocket, true);
  assert.ok(filterCommands("oráculo", "Diversão").some((c) => c.name === "/oraculo"));
  assert.ok(filterCommands("coinflip", "Diversão").some((c) => c.name === "/girarmoeda"));
  assert.equal(new Set(names).size, names.length);
  const groups = groupCommandsByCategory(COMMAND_CATALOG);
  assert.deepEqual(groups.map((g) => g.category), [...COMMAND_CATEGORIES]);
  assert.equal(groups.reduce((n, g) => n + g.commands.length, 0), COMMAND_CATALOG.length);
  const ping = COMMAND_CATALOG.find((c) => c.name === "/sophia ping");
  assert.equal(ping.pocket, true);
  assert.deepEqual(commandSynonymsWithPrefix(ping, "s!"), ["s!sophia ping", "s!ping"]);
  assert.deepEqual(commandSynonymsWithPrefix(ping, "  "), ["s!sophia ping", "s!ping"]);
  assert.equal(COMMAND_CATALOG.find((c) => c.name === "/webhook enviar json").pocket, false);
  assert.equal(COMMAND_CATALOG.filter((c) => c.kind !== "slash").length, 7);
  // Busca alcança sinônimo e ignora acento/caixa.
  assert.ok(filterCommands("BOTINFO", "Todas").some((c) => c.name === "/sophia info"));
  assert.ok(filterCommands("figurinha", "Menus de contexto").length >= 1);
  assert.ok(filterCommands("icone", "Discord").some((c) => c.name === "/servidor icone"));
});

test("toggle de comando: RBAC por guild_id e demo em memória", () => {
  assert.notEqual(commandToggleKey("111", "/ban"), commandToggleKey("222", "/ban"));
  assert.equal(commandToggleAccess({ demo: true, canManage: false, readOnly: true }).enabled, true);
  const member = commandToggleAccess({ demo: false, canManage: false, readOnly: false });
  assert.equal(member.enabled, false);
  assert.match(member.reason, /gestão/);
  assert.equal(commandToggleAccess({ demo: false, canManage: true, readOnly: true }).reason,
    "Somente leitura");
  const manager = commandToggleAccess({ demo: false, canManage: true, readOnly: false });
  assert.equal(manager.enabled, true);
  assert.equal(manager.reason, null);
});

import {
  MESSAGE_PLACEHOLDERS, MESSAGE_TEMPLATES, defaultJoinLeaveConfig, emptyEmbed,
  emptyJoinLeaveMessage, formatMessageJson, joinLeaveAccess, messageFromJson,
  messageTemplateById, messageToJson, renderPlaceholders,
  validDeleteAfterSeconds, validateJoinLeaveMessage,
} from "../dist/app/panels.js";

test("entrada/saída: padrão, templates e placeholders", () => {
  const config = defaultJoinLeaveConfig();
  assert.equal(config.joinEnabled, true);
  assert.equal(config.leaveEnabled, false);
  assert.equal(config.dmEnabled, false);
  assert.equal(config.deleteAfterSeconds, 0);
  assert.match(config.messages.entrada.content, /\{@user\}/);
  assert.equal(MESSAGE_TEMPLATES.length, 8);
  assert.equal(messageTemplateById("embed-avatar").label, "Embed com Avatar");
  assert.equal(messageTemplateById("inexistente"), null);
  const ctx = {
    userMention: "@Sophia", userName: "Sophia", userAvatar: "https://cdn.example/a.png",
    userId: "123", userDiscriminator: "0000", userTag: "@sophia",
    guildName: "MAB GEEK", guildSize: "226", guildIcon: "https://cdn.example/i.png",
  };
  assert.equal(
    renderPlaceholders("Bem-vindo(a) : {@user}! {guild.name} tem {guild.size}. {desconhecido}", ctx),
    "Bem-vindo(a) : @Sophia! MAB GEEK tem 226. {desconhecido}");
  assert.equal(renderPlaceholders("{usuario} em {servidor}: {total}", ctx),
    "@Sophia em MAB GEEK: 226");
  assert.ok(MESSAGE_PLACEHOLDERS.some((x) => x.placeholder.includes("{@user}")));
  assert.ok(MESSAGE_PLACEHOLDERS.some((x) => x.placeholder.includes("{guild.icon}")));
});

test("editor: importar JSON, formatar, round-trip e validação", () => {
  const imported = messageFromJson(JSON.stringify({
    embed: { title: "Oi", description: "A Sophia é muito fofa!", color: 0x8b32ff,
      fields: [{ name: "A", value: "B", inline: true }] },
  }));
  assert.equal(imported.embeds[0].title, "Oi");
  assert.equal(imported.embeds[0].color, "#8b32ff");
  assert.equal(imported.embeds[0].fields[0].inline, true);
  const bare = messageFromJson('{"title":"Só embed","color":"#FF42AA"}');
  assert.equal(bare.embeds[0].color, "#ff42aa");
  const full = messageFromJson(messageToJson(emptyJoinLeaveMessage({
    mode: "components-v2", content: "Bem-vindo(a) : {@user}!",
    embeds: [emptyEmbed({ title: "T", description: "D" })],
    buttonRows: [[{ label: "Regras", url: "https://discord.com", emoji: "📜" }]],
  })));
  assert.equal(full.mode, "components-v2");
  assert.equal(full.buttonRows[0][0].label, "Regras");
  assert.match(formatMessageJson('{"content":"oi","embeds":[]}'), /"content": "oi"/);
  assert.throws(() => messageFromJson("{quebrado"), /JSON inválido/);
  assert.throws(() => messageFromJson("{}"), /JSON vazio/);
  assert.deepEqual(validateJoinLeaveMessage(emptyJoinLeaveMessage({ content: "oi" })), []);
  assert.ok(validateJoinLeaveMessage(emptyJoinLeaveMessage()).length >= 1);
  assert.ok(validateJoinLeaveMessage(emptyJoinLeaveMessage({
    content: "x".repeat(2001),
  })).some((e) => e.includes("2.000")));
  assert.ok(validateJoinLeaveMessage(emptyJoinLeaveMessage({
    embeds: [emptyEmbed({ color: "roxo", imageUrl: "ftp://x" })],
  })).length >= 2);
  assert.ok(validateJoinLeaveMessage(emptyJoinLeaveMessage({
    content: "oi",
    buttonRows: [[{ label: "", url: "sem-url", emoji: "" }]],
  })).length >= 2);
  assert.equal(validDeleteAfterSeconds(0), true);
  assert.equal(validDeleteAfterSeconds(60), true);
  assert.equal(validDeleteAfterSeconds(-1), false);
  assert.equal(validDeleteAfterSeconds(1.5), false);
});

test("entrada/saída: RBAC por guild_id, demo em memória e real honesto", () => {
  assert.equal(joinLeaveAccess({ demo: true, canManage: false, readOnly: true }).enabled, true);
  const member = joinLeaveAccess({ demo: false, canManage: false, readOnly: false });
  assert.equal(member.enabled, false);
  assert.match(member.reason, /gestão/);
  assert.equal(joinLeaveAccess({ demo: false, canManage: true, readOnly: true }).reason,
    "Somente leitura");
  assert.equal(joinLeaveAccess({ demo: false, canManage: true, readOnly: false }).enabled, true);
});

import {
  EMBED_COMMAND, embedCommandPayload, validateEmbedCommand, welcomeEmbedExample,
} from "../dist/app/panels.js";

test("comando /embed: catálogo, parâmetros, prévia e entrega PR nº 39", () => {
  const embed = COMMAND_CATALOG.find((c) => c.name === "/embed");
  assert.ok(embed);
  assert.equal(embed.category, "Conteúdo");
  assert.deepEqual(commandSynonymsWithPrefix(embed, "!"), ["!embed", "!criar-embed"]);
  assert.ok(filterCommands("embed", "Conteúdo").some((c) => c.name === "/embed"));
  assert.equal(EMBED_COMMAND.slash, "/embed");
  assert.equal(EMBED_COMMAND.backendStatus, "entregue");
  assert.match(EMBED_COMMAND.backendRequirement, /PR nº 39/);
  for (const name of ["titulo", "descricao", "imagem", "imagem_rodape",
    "rodape", "cor", "campo"]) {
    assert.ok(EMBED_COMMAND.parameters.some((p) => p.name === name), name);
  }
  const welcome = welcomeEmbedExample();
  assert.deepEqual(validateEmbedCommand(welcome), []);
  assert.equal(welcome.embeds[0].fields[0].name, "Primeiros passos");
  assert.equal(welcome.embeds[0].color, "#8b32ff");
  assert.ok(welcome.embeds[0].footerText.includes("Sophia"));
  const payload = JSON.parse(embedCommandPayload(welcome));
  assert.equal(payload.embeds[0].title, welcome.embeds[0].title);
  assert.ok(validateEmbedCommand(emptyJoinLeaveMessage({ content: "oi" })).length >= 1);
  assert.throws(
    () => embedCommandPayload(emptyJoinLeaveMessage({
      embeds: [emptyEmbed({ color: "roxo" })],
    })), /hexadecimal/);
});

import {
  simulateCommandTest, simulateReactionRole, validateReactionRoleDraft,
} from "../dist/app/panels.js";

test("teste de comando: prefixo, toggle, global e bot ainda sem comando", () => {
  const opts = { prefix: "s!", disabledNames: new Set(), commandsEnabled: true };
  assert.equal(simulateCommandTest("/sophia ping", opts).status, "disponivel");
  assert.equal(simulateCommandTest("s!ping", opts).command.name, "/sophia ping");
  assert.equal(simulateCommandTest("!help", opts).status, "disponivel");
  assert.equal(simulateCommandTest("!status", opts).status, "disponivel");
  assert.equal(simulateCommandTest("/embed", opts).status, "disponivel");
  assert.equal(simulateCommandTest("/embed",
    { ...opts, disabledNames: new Set(["embed"]) }).status, "desativado");
  assert.equal(simulateCommandTest("/ban", opts).status, "aguardando-bot");
  assert.equal(simulateCommandTest("/nao-existe", opts).status, "desconhecido");
  assert.equal(simulateCommandTest("  ", opts).status, "vazio");
  const off = simulateCommandTest("/sophia ping",
    { ...opts, disabledNames: new Set(["/sophia ping"]) });
  assert.equal(off.status, "desativado");
  assert.match(off.reply, /desativado neste servidor/);
  const globalOff = simulateCommandTest("s!ping", { ...opts, commandsEnabled: false });
  assert.equal(globalOff.status, "global-desativado");
});

test("cargos por reação: validação de pares e simulação unique", () => {
  const pairs = [
    { emoji: "🎮", roleId: "jogador", label: "Jogador" },
    { emoji: "🎨", roleId: "criativo", label: "Criativo" },
  ];
  const draft = { title: "Cargos", description: "", channelId: "123",
    mode: "unique", pairs };
  assert.deepEqual(validateReactionRoleDraft(draft), []);
  assert.ok(validateReactionRoleDraft({ ...draft, title: "", channelId: "" }).length >= 2);
  assert.ok(validateReactionRoleDraft({ ...draft, pairs: [] })
    .some((e) => e.includes("pelo menos um par")));
  assert.ok(validateReactionRoleDraft({ ...draft,
    pairs: [pairs[0], { emoji: "🎮", roleId: "outro", label: "Outro" }] })
    .some((e) => e.includes("Emoji repetido")));
  assert.ok(validateReactionRoleDraft({ ...draft,
    pairs: [pairs[0], { emoji: "⭐", roleId: "jogador", label: "Dup" }] })
    .some((e) => e.includes("Cargo repetido")));
  const first = simulateReactionRole([], pairs[0], "unique", pairs);
  assert.deepEqual(first.roleIds, ["jogador"]);
  const swapped = simulateReactionRole(first.roleIds, pairs[1], "unique", pairs);
  assert.deepEqual(swapped.roleIds, ["criativo"]);
  assert.deepEqual(swapped.added, ["criativo"]);
  assert.deepEqual(swapped.removed, ["jogador"]);
  const removed = simulateReactionRole(swapped.roleIds, pairs[1], "unique", pairs);
  assert.deepEqual(removed.roleIds, []);
  const normal = simulateReactionRole(["jogador"], pairs[1], "normal", pairs);
  assert.deepEqual(normal.roleIds.sort(), ["criativo", "jogador"]);
});

test("convite do bot: só authorize oficial bot+commands, permissões completas (Administrator)", () => {
  const full = "https://discord.com/oauth2/authorize?client_id=123456789012345678&permissions=8&scope=bot%20applications.commands";
  assert.equal(inviteUrl(full), full); // Administrator = permitir tudo
  const partial = "https://discord.com/oauth2/authorize?client_id=123456789012345678&permissions=268435456&scope=bot%20applications.commands";
  assert.equal(inviteUrl(partial), null); // sem Administrator: recusado
  assert.equal(inviteUrl("https://evil.example/oauth2/authorize?client_id=123456789012345678&permissions=0&scope=bot%20applications.commands"), null);
  assert.equal(inviteUrl("https://discord.com/oauth2/authorize?client_id=PENDENTE&permissions=0&scope=bot%20applications.commands"), null);
  assert.equal(inviteUrl("https://discord.com/oauth2/authorize?client_id=123456789012345678&permissions=0&scope=identify%20guilds"), null);
  assert.equal(inviteUrl(null), null);
  assert.equal(inviteUrl(undefined), null);
});

test("callback auth_error: aviso amigável por motivo, sem JSON cru", () => {
  assert.match(authErrorMessage("?auth_error=cancelled"), /cancelado/);
  assert.match(authErrorMessage("?auth_error=missing_code"), /não concluiu/);
  assert.match(authErrorMessage("?auth_error=login_failed"), /Não foi possível/);
  assert.match(authErrorMessage("?auth_error=qualquer"), /Não foi possível/);
  assert.equal(authErrorMessage(""), null);
  assert.equal(authErrorMessage("?demo=1"), null);
});


test("tema/idioma persistem em cookie first-party, sem sessão/localStorage", () => {
  const cookie = uiPreferencesCookie({ theme: "light", locale: "es-ES" }, true);
  assert.match(cookie, /^sophia_ui_preferences=/);
  assert.match(cookie, /Path=\/; Max-Age=31536000; SameSite=Lax; Secure/);
  assert.deepEqual(parseUiPreferencesCookie(`outro=1; ${cookie}`), {
    theme: "light", locale: "es-ES",
  });
  assert.equal(parseUiPreferencesCookie("sophia_ui_preferences=%7Bquebrado"), null);
  assert.equal(parseUiPreferencesCookie(""), null);
});
