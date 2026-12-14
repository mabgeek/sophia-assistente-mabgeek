// Teste simples, sem dependências: extrai buildPayload/validatePayload do
// index.html e valida a estrutura do payload gerado + o exemplo em examples/.
// Uso: node tests/test-payload.mjs
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import assert from "node:assert";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const html = readFileSync(join(root, "index.html"), "utf8");

const start = html.indexOf("// [buildPayload:start]");
const end = html.indexOf("// [buildPayload:end]");
assert(start !== -1 && end > start, "marcadores buildPayload não encontrados no index.html");
const code = html.slice(start, end);
const { buildPayload, validatePayload, LIMITS, buildComponents, stateFromComponents,
        hasInteractiveComponents, stripInteractiveComponents, parseEmoji,
        IS_COMPONENTS_V2, buildComponentsV2, validateComponentsV2,
        createTemplate, validateTemplate, templateVariables, applyTemplateVariables,
        serializeTemplates, parseTemplates, BUILTIN_TEMPLATES,
        createSchedule, validateSchedule, nextRunAt, dueSchedules, advanceSchedule,
        serializeSchedules, parseSchedules, stripSecrets } = new Function(
  code + "\nreturn { buildPayload, validatePayload, LIMITS, buildComponents, stateFromComponents," +
         " hasInteractiveComponents, stripInteractiveComponents, parseEmoji," +
         " IS_COMPONENTS_V2, buildComponentsV2, validateComponentsV2," +
         " createTemplate, validateTemplate, templateVariables, applyTemplateVariables," +
         " serializeTemplates, parseTemplates, BUILTIN_TEMPLATES," +
         " createSchedule, validateSchedule, nextRunAt, dueSchedules, advanceSchedule," +
         " serializeSchedules, parseSchedules, stripSecrets };"
)();

// 1) Payload completo a partir de um estado de exemplo
const payload = buildPayload({
  username: "Sophia | MabGeek",
  avatar_url: "https://example.com/avatar.png",
  content: "Novidade!",
  title: "🎮 Novidades da MabGeek",
  url: "https://mabgeek.com.br/novidades",
  description: "Confira as **novidades** da semana!",
  color: "#7C5CFF",
  author: { name: "MabGeek", url: "", icon_url: "" },
  thumbnail: "",
  image: "https://example.com/banner.png",
  footer: { text: "MabGeek — Desenvolvimento", icon_url: "" },
  timestamp: "2026-12-13T23:41:00.000Z",
  fields: [
    { name: "📅 Evento", value: "Live de sábado, às 19h", inline: true },
    { name: "💬 Comunidade", value: "Participe do Discord!", inline: false },
    { name: "", value: "campo vazio deve ser descartado", inline: false }
  ]
});

assert.strictEqual(payload.username, "Sophia | MabGeek");
assert.strictEqual(payload.content, "Novidade!");
assert.strictEqual(payload.embeds.length, 1);
const embed = payload.embeds[0];
assert.strictEqual(embed.color, 0x7c5cff, "cor hex deve virar inteiro");
assert.strictEqual(embed.author.name, "MabGeek");
assert.strictEqual(embed.image.url, "https://example.com/banner.png");
assert.strictEqual(embed.timestamp, "2026-12-13T23:41:00.000Z");
assert.strictEqual(embed.fields.length, 2, "campo sem nome deve ser descartado");
assert.strictEqual(embed.fields[0].inline, true);
assert.strictEqual("inline" in embed.fields[1], false, "inline=false é omitido");
assert.deepStrictEqual(validatePayload(payload), [], "payload válido não deve ter erros");

// 2) Estado vazio -> payload vazio, com erro de validação
const empty = buildPayload({ author: {}, footer: {}, fields: [] });
assert.deepStrictEqual(empty, {});
assert(validatePayload(empty).length >= 1, "payload vazio deve gerar erro");

// 3) Limites do Discord são detectados
const tooLong = buildPayload({
  title: "x".repeat(LIMITS.title + 1),
  author: {}, footer: {},
  fields: Array.from({ length: LIMITS.maxFields + 5 }, (_, i) => ({
    name: "Campo " + i, value: "valor", inline: false
  }))
});
assert.strictEqual(tooLong.embeds[0].fields.length, LIMITS.maxFields, "campos cortados em 25");
assert(validatePayload(tooLong).some(e => e.includes("Título")), "título longo deve gerar erro");

// 4) Exemplo versionado é um payload válido
const example = JSON.parse(readFileSync(join(root, "examples/exemplo-embed.json"), "utf8"));
assert.deepStrictEqual(validatePayload(example), [], "examples/exemplo-embed.json deve ser válido");
assert.strictEqual(example.embeds[0].color, 0x7c5cff);

// 5) Fase 2: botões (link + ação) e menu de seleção no payload
const withComponents = buildPayload({
  title: "Novidades", author: {}, footer: {}, fields: [],
  components: [
    { kind: "buttons", buttons: [
      { style: "link", label: "Loja", emoji: "🛒", url: "https://mabgeek.com.br" },
      { style: "primary", label: "Participar", emoji: "🎮", custom_id: "sophia:role:eventos" },
      { style: "danger", label: "Sair", custom_id: "sophia:role:sair", disabled: true },
      { style: "secondary", label: "", custom_id: "" } // vazio: descartado
    ]},
    { kind: "select", select: {
      custom_id: "sophia:interesses", placeholder: "Escolha…",
      min_values: 0, max_values: 2,
      options: [
        { label: "Games", value: "games", description: "Novidades", emoji: "🎮" },
        { label: "Eventos", value: "eventos", emoji: "mabgeek:123456789012345678", default: true }
      ]
    }}
  ]
});
assert.strictEqual(withComponents.components.length, 2);
const [linkButton, actionButton, dangerButton] = withComponents.components[0].components;
assert.deepStrictEqual(
  { type: linkButton.type, style: linkButton.style, url: linkButton.url },
  { type: 2, style: 5, url: "https://mabgeek.com.br" });
assert.strictEqual("custom_id" in linkButton, false, "botão de link não leva custom_id");
assert.strictEqual(actionButton.style, 1);
assert.strictEqual(actionButton.custom_id, "sophia:role:eventos");
assert.deepStrictEqual(actionButton.emoji, { name: "🎮" });
assert.strictEqual(dangerButton.style, 4);
assert.strictEqual(dangerButton.disabled, true);
assert.strictEqual(withComponents.components[0].components.length, 3, "botão vazio descartado");
const select = withComponents.components[1].components[0];
assert.strictEqual(select.type, 3);
assert.strictEqual(select.min_values, 0);
assert.strictEqual(select.max_values, 2);
assert.deepStrictEqual(select.options[1].emoji, { name: "mabgeek", id: "123456789012345678" });
assert.strictEqual(select.options[1].default, true);
assert.deepStrictEqual(validatePayload(withComponents), [], "payload com componentes válido");

// 6) Interativo × webhook: detecção e remoção mantendo link
assert.strictEqual(hasInteractiveComponents(withComponents), true);
const stripped = stripInteractiveComponents(withComponents);
assert.strictEqual(stripped.components.length, 1, "linha do menu removida");
assert.strictEqual(stripped.components[0].components.length, 1, "só o botão de link fica");
assert.strictEqual(stripped.components[0].components[0].style, 5);
assert.strictEqual(hasInteractiveComponents(stripped), false);
assert.strictEqual(hasInteractiveComponents(payload), false, "sem componentes não é interativo");

// 7) Importação: payload com components reconstrói o estado do editor (round-trip)
const roundTrip = buildComponents(stateFromComponents(withComponents.components));
assert.deepStrictEqual(roundTrip, withComponents.components, "round-trip components deve ser idêntico");
assert.deepStrictEqual(parseEmoji("<a:party:123456789012345678>"),
  { name: "party", id: "123456789012345678", animated: true });

// 8) Validações de limites/regras dos componentes
const errorsOf = components => validatePayload({ content: "oi", components });
const button = (over = {}) => ({ type: 2, style: 1, label: "Ok", custom_id: "sophia:role:x", ...over });
const rowOf = (...items) => [{ type: 1, components: items }];

assert(errorsOf(Array.from({ length: 6 }, (_, i) =>
  ({ type: 1, components: [button({ custom_id: "id:" + i })] })))
  .some(e => e.includes("linhas de ação")), "máx. 5 linhas");
assert(errorsOf(rowOf(...Array.from({ length: 6 }, (_, i) => button({ custom_id: "id:" + i }))))
  .some(e => e.includes("botões por linha")), "máx. 5 botões por linha");
assert(errorsOf(rowOf(button({ label: "x".repeat(LIMITS.buttonLabel + 1) })))
  .some(e => e.includes("label passa")), "label máx. 80");
assert(errorsOf(rowOf(button({ custom_id: "x".repeat(LIMITS.customId + 1) })))
  .some(e => e.includes("custom_id passa")), "custom_id máx. 100");
assert(errorsOf(rowOf(button({ custom_id: "" })))
  .some(e => e.includes("custom_id é obrigatório")), "botão de ação exige custom_id");
assert(errorsOf(rowOf(button(), button()))
  .some(e => e.includes("custom_id duplicado")), "custom_id único");
assert(errorsOf(rowOf({ type: 2, style: 5, label: "Link" }))
  .some(e => e.includes("URL válida")), "botão de link exige URL");
assert(errorsOf(rowOf({ type: 2, style: 5, label: "Link", url: "https://mabgeek.com.br", custom_id: "x" }))
  .some(e => e.includes("não pode ter custom_id")), "link não pode ter custom_id");
assert(errorsOf(rowOf(button({ label: "", emoji: undefined })))
  .some(e => e.includes("label ou emoji")), "botão precisa de label ou emoji");

const selectOf = (over = {}) => rowOf({ type: 3, custom_id: "sophia:menu",
  options: [{ label: "A", value: "a" }], ...over });
assert(errorsOf([...selectOf(), ...rowOf(button())]).length === 0, "menu sozinho na linha é válido");
assert(errorsOf(rowOf(selectOf()[0].components[0], button()))
  .some(e => e.includes("ocupa a linha inteira")), "menu não divide linha com botão");
assert(errorsOf(selectOf({ options: [] })).some(e => e.includes("ao menos 1 opção")));
assert(errorsOf(selectOf({ options: Array.from({ length: 26 }, (_, i) =>
  ({ label: "Opção " + i, value: "v" + i })) }))
  .some(e => e.includes("opções por menu")), "máx. 25 opções");
assert(errorsOf(selectOf({ options: [{ label: "A", value: "a" }, { label: "B", value: "a" }] }))
  .some(e => e.includes("value duplicado")), "value único no menu");
assert(errorsOf(selectOf({ options: [{ label: "", value: "" }] }))
  .some(e => e.includes("label é obrigatório")), "opção exige label/value");
assert(errorsOf(selectOf({ min_values: 2, max_values: 1 }))
  .some(e => e.includes("min_values")), "min não pode passar de max");
assert(errorsOf(selectOf({ max_values: 5 }))
  .some(e => e.includes("quantidade de opções")), "max não pode passar das opções");
assert(errorsOf(selectOf({ placeholder: "x".repeat(LIMITS.selectPlaceholder + 1) }))
  .some(e => e.includes("placeholder passa")), "placeholder máx. 150");

// 9) Exemplo com componentes é válido e interativo
const exampleComponents = JSON.parse(
  readFileSync(join(root, "examples/exemplo-componentes.json"), "utf8"));
assert.deepStrictEqual(validatePayload(exampleComponents), [],
  "examples/exemplo-componentes.json deve ser válido");
assert.strictEqual(hasInteractiveComponents(exampleComponents), true);
assert.deepStrictEqual(buildComponents(stateFromComponents(exampleComponents.components)),
  exampleComponents.components, "exemplo deve sobreviver ao round-trip de importação");

// 10) Fase 3 — templates: variáveis, aplicação, export/import sem segredos
assert.deepStrictEqual(templateVariables({ content: "{{b}} {{ a }} {{b}}" }), ["a", "b"]);
const tpl = createTemplate("Anúncio", {
  content: "{{mencao}}", webhook_url: "https://discord.com/api/webhooks/SEGREDO",
  embeds: [{ title: "{{titulo}}" }]
}, "2026-12-14T00:00:00.000Z");
assert.deepStrictEqual(tpl.variables, ["mencao", "titulo"]);
assert.strictEqual("webhook_url" in tpl.payload, false, "template nunca guarda webhook");
assert.deepStrictEqual(validateTemplate(tpl), []);
const applied = applyTemplateVariables(tpl.payload, { titulo: "Novidade!" });
assert.strictEqual(applied.embeds[0].title, "Novidade!");
assert.strictEqual(applied.content, "{{mencao}}", "variável sem valor permanece");
assert.deepStrictEqual(parseTemplates(serializeTemplates([tpl]))[0].name, "Anúncio");
assert(BUILTIN_TEMPLATES.length >= 3 && BUILTIN_TEMPLATES.every(t => validateTemplate(t).length === 0),
  "templates embutidos válidos");
const exampleTemplate = parseTemplates(readFileSync(join(root, "examples/exemplo-template.json"), "utf8"));
assert.strictEqual(exampleTemplate.length, 1);
assert.throws(() => parseTemplates('{"templates":[{"name":"x"}]}'), /Template/);
assert.deepStrictEqual(stripSecrets({ a: { token: "x", b: 1 } }), { a: { b: 1 } });

// 11) Fase 3 — agendamento local: criação, recorrência, vencidos, avanço
const sched = createSchedule({ name: "Live", run_at: "2026-12-19T22:00:00.000Z",
  recurrence: "weekly", payload: { content: "oi", webhook_url: "segredo" } },
  "2026-12-14T00:00:00.000Z");
assert.strictEqual("webhook_url" in sched.payload, false, "agendamento nunca guarda webhook");
assert.deepStrictEqual(validateSchedule(sched), []);
assert.strictEqual(nextRunAt(sched, "2026-12-20T00:00:00.000Z"), "2026-12-26T22:00:00.000Z");
assert.strictEqual(nextRunAt({ ...sched, recurrence: "once" }, "2026-12-20T00:00:00.000Z"), null);
assert.strictEqual(dueSchedules([sched], "2026-12-19T22:00:00.000Z").length, 1);
assert.strictEqual(dueSchedules([{ ...sched, enabled: false }], "2026-12-20T00:00:00.000Z").length, 0);
const advanced = advanceSchedule(sched, "2026-12-19T22:00:05.000Z");
assert.strictEqual(advanced.run_at, "2026-12-26T22:00:00.000Z");
assert.strictEqual(advanced.last_run_at, "2026-12-19T22:00:05.000Z");
assert.strictEqual(advanceSchedule({ ...sched, recurrence: "once" }).enabled, false);
assert.strictEqual(parseSchedules(serializeSchedules([sched]))[0].id, sched.id);
const exampleSchedule = parseSchedules(readFileSync(join(root, "examples/exemplo-agendamento.json"), "utf8"));
assert.strictEqual(exampleSchedule[0].recurrence, "weekly");
assert.throws(() => createSchedule({ run_at: "não é data", payload: {} }), /data\/hora/);

// 12) Fase 3 — Components V2: construção, flag, validações e exemplo
const v2Payload = buildPayload({
  username: "Sophia | MabGeek", content: "ignorado no V2", title: "ignorado",
  author: {}, footer: {}, fields: [], color: "#7C5CFF",
  components: [{ kind: "buttons", buttons: [
    { style: "link", label: "Loja", url: "https://mabgeek.com.br" },
    { style: "primary", label: "Participar", custom_id: "sophia:role:eventos" } ] }],
  components_v2: { enabled: true, heading: "## Novidades", body: "Confira!",
    separator: true, section_text: "Live sábado", section_thumbnail: "https://example.com/t.png",
    gallery: "https://example.com/a.png\nhttps://example.com/b.png" }
});
assert.strictEqual(v2Payload.flags, IS_COMPONENTS_V2);
assert.strictEqual("content" in v2Payload, false, "V2 sem content");
assert.strictEqual("embeds" in v2Payload, false, "V2 sem embeds");
const container = v2Payload.components[0];
assert.strictEqual(container.type, 17);
assert.strictEqual(container.accent_color, 0x7c5cff);
assert.deepStrictEqual(container.components.map(c => c.type), [10, 10, 14, 9, 12, 1]);
assert.strictEqual(container.components[4].items.length, 2);
assert.deepStrictEqual(validatePayload(v2Payload), [], "payload V2 válido");
assert.strictEqual(hasInteractiveComponents(v2Payload), true, "interativo dentro do container");
const v2Stripped = stripInteractiveComponents(v2Payload);
assert.strictEqual(hasInteractiveComponents(v2Stripped), false);
assert.strictEqual(v2Stripped.components[0].components.at(-1).components[0].style, 5,
  "botão de link mantido no container");
assert(validatePayload({ flags: IS_COMPONENTS_V2, content: "x", components: v2Payload.components })
  .some(e => e.includes("não pode ir junto")), "V2 + content é erro");
assert(validateComponentsV2([{ type: 17, components: [{ type: 10, content: "" }] }])
  .some(e => e.includes("Text Display")));
assert(validateComponentsV2([{ type: 12, items: Array.from({ length: 11 },
  () => ({ media: { url: "https://example.com/a.png" } })) }])
  .some(e => e.includes("1 a 10")));
assert.deepStrictEqual(buildComponentsV2({ components_v2: { enabled: false } }), []);
const exampleV2 = JSON.parse(readFileSync(join(root, "examples/exemplo-components-v2.json"), "utf8"));
assert.deepStrictEqual(validatePayload(exampleV2), [], "exemplo V2 válido");

console.log("✅ Todos os testes do payload passaram (fases 1, 2 e 3).");
