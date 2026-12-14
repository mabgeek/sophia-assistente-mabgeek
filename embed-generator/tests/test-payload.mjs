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
        hasInteractiveComponents, stripInteractiveComponents, parseEmoji } = new Function(
  code + "\nreturn { buildPayload, validatePayload, LIMITS, buildComponents, stateFromComponents," +
         " hasInteractiveComponents, stripInteractiveComponents, parseEmoji };"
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

console.log("✅ Todos os testes do payload passaram (fases 1 e 2).");
