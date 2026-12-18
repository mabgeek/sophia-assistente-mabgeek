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

test("página inteira: toda chave data-i18n* do index.html existe em EN e ES", async () => {
  const { readFile } = await import("node:fs/promises");
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const keys = [...html.matchAll(/data-i18n(?:-aria|-placeholder|-alt|-content)?="([^"]+)"/g)]
    .map((m) => m[1].replaceAll("&amp;", "&").replaceAll("&quot;", '"'));
  assert.ok(keys.length > 90, `${keys.length} chaves no index`);
  for (const key of new Set(keys)) {
    assert.ok(key in EN, `EN sem: ${key}`);
    assert.ok(key in ES, `ES sem: ${key}`);
  }
  // seções antes só em PT: funcionalidades, identidade, planos, fluxo, Trello, CTA, rodapé
  assert.equal(translate("en-US", "Transforme seu servidor em um lugar fantástico"), "Turn your server into a fantastic place");
  assert.equal(translate("es-ES", "Moderação sem dor de cabeça"), "Moderación sin dolores de cabeza");
  assert.equal(translate("en-US", "Assinar no painel"), "Subscribe in the panel");
  assert.equal(translate("en-US", "Bora deixar o servidor incrível?"), "Let's make the server amazing?");
  assert.match(translate("es-ES", "Assistente geek da MAB Geek · Sua comunidade no Discord, organizada com sabedoria!"), /Asistente geek/);
  // cards de comandos dinâmicos da home também traduzem
  assert.equal(translate("en-US", "Social"), "Social");
  assert.match(translate("es-ES", "Lista todos os comandos disponíveis no servidor."), /Lista todos los comandos/);
});

test("tema padrão escuro do protótipo, toggle claro visível na página inteira", async () => {
  const { readFile } = await import("node:fs/promises");
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  assert.match(html, /<body class="dark">/);
  assert.match(html, /id="themeBtn"[^>]*aria-pressed="true"><svg class="theme-icon"/);
  assert.match(app, /applyTheme\(cookiePreferences\?\.theme \?\? "dark"\)/);
  assert.match(app, /const dark = theme !== "light"/);
  assert.match(app, /classList\.toggle\("light", !dark\)/);
  assert.match(app, /data-i18n-alt/); assert.match(app, /data-i18n-content/);
  // escuro só via body.dark (nada de fundo escuro incondicional travando o claro)
  assert.doesNotMatch(css, /^#homeView\{background:#17102e/m);
  assert.doesNotMatch(css, /^body\{background:#17102e/m);
  assert.match(css, /body\.dark #homeView\{background:#17102e/);
  // claro completo: home, cards, onda, painel, modal e formulários
  for (const rule of [/body\.light #homeView\{background:var\(--paper\)/,
    /body\.light \.wave path\{fill:#fbfaff\}/,
    /body\.light \.cmd-card,body\.light \.id-card,body\.light \.passo,body\.light \.tcard\{background:#fff/,
    /body\.light #panelView\{background:var\(--paper\)/,
    /body\.light \.card,body\.light \.modal-card\{background:#fff/,
    /body\.light input\[type=text\]/]) assert.match(css, rule);
});

test("hero desktop: Convidar/Saiba/Painel e chips na mesma linha, botões funcionando", async () => {
  const { readFile } = await import("node:fs/promises");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  assert.match(css, /\.hero-ctas\{display:flex;flex-wrap:nowrap;gap:14px\}/);
  assert.match(css, /\.hero-chips\{display:flex;flex-wrap:nowrap;gap:10px/);
  assert.match(css, /\.hero-ctas \.btn\{white-space:nowrap/);
  assert.match(css, /\.hero-chips span\{white-space:nowrap/);
  assert.match(css, /@media\(max-width:1023px\)\{\s*\.hero-ctas,\.hero-chips\{flex-wrap:wrap\}/);
  assert.match(app, /\$\("#addBtn"\)\.addEventListener\("click", invite\)/);
  assert.match(app, /\$\("#panelBtn"\)\.addEventListener\("click", openControlPanel\)/);
  assert.match(app, /\$\("#learnBtn"\)\.addEventListener\("click"/);
  assert.match(app, /getElementById\("features"\)\?\.scrollIntoView/);
});

test("comandos na escala do protótipo: container, busca e cards grandes", async () => {
  const { readFile } = await import("node:fs/promises");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  assert.match(css, /section#commands\{max-width:1120px\}/);
  assert.match(css, /\.cmd-tools input\{[^}]*font-size:18px;padding:16px 22px[^}]*width:min\(640px,100%\)/);
  assert.match(css, /\.cmd-grid\{[^}]*minmax\(min\(240px,100%\),1fr\)\);gap:14px/);
  assert.match(css, /\.cmd-card\{[^}]*border-radius:18px;padding:16px 18px/);
  assert.match(css, /\.cmd-card code\{[^}]*font-size:19px/);
  assert.match(css, /\.cmd-card p\{[^}]*font-size:17px;line-height:1\.55/);
  assert.match(css, /\.cmd-cat\{font-size:13px/);
});

test("botões do topo ligados primeiro: menu, PT-BR, Tema e Entrar", async () => {
  const { readFile } = await import("node:fs/promises");
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  const api = await readFile(new URL("../src/api.ts", import.meta.url), "utf8");
  const bind = app.slice(app.indexOf("function bindChrome"));
  const order = ['"[data-nav]"', '"#themeBtn"', '"#langSelect"', '"#loginBtn"', '"#commandSearch"']
    .map((x) => bind.indexOf(x));
  assert.ok(order.every((x) => x >= 0), order.join(","));
  assert.deepEqual(order, [...order].sort((a, b) => a - b), "topo antes dos controles secundários");
  assert.equal((app.match(/\$\("#loginBtn"\)\.addEventListener/g) || []).length, 1);
  assert.equal((app.match(/\$\("#themeBtn"\)\.addEventListener/g) || []).length, 1);
  assert.match(app, /bindChrome\(\);\s+renderHome\(\);/);
  assert.match(app, /Carregando a Sophia… tente de novo em instantes\./);
  assert.match(api, /signal: AbortSignal\.timeout\(8000\)/);
});


test("todas as páginas: toda chave t() e data-i18n* existe em EN e ES", async () => {
  const { readFile } = await import("node:fs/promises");
  const sources = await Promise.all([
    "../src/app.ts", "../src/panels.ts", "../index.html",
  ].map((path) => readFile(new URL(path, import.meta.url), "utf8")));
  const keys = new Set();
  for (const source of sources) {
    for (const m of source.matchAll(/\bt\("((?:\\.|[^"\\])*)"\)/g)) {
      keys.add(JSON.parse(`"${m[1]}"`));
    }
    for (const m of source.matchAll(/data-i18n(?:-[a-z]+)?="([^"]+)"/g)) {
      keys.add(m[1].replaceAll("&amp;", "&"));
    }
  }
  assert.ok(keys.size > 650, `${keys.size} chaves`);
  for (const key of keys) {
    assert.ok(key in EN, `EN sem: ${key}`);
    assert.ok(key in ES, `ES sem: ${key}`);
  }
});
