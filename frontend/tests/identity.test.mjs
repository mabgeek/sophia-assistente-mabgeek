import test from "node:test";
import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";

test("identidade aprovada usa artes versionadas, sem emoji coruja no hero/marca", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  assert.match(html, /assets\/sophia-hero-referencia\.svg/);
  assert.doesNotMatch(html, /class="(?:owl|mascot)">🦉/);
  assert.match(html, /Oi, eu sou a/); assert.match(html, /assets\/sophia-hero-referencia\.svg/); assert.match(css, /\.hero-name\{[^}]*Pacifico/); assert.match(css, /linear-gradient\(120deg,#1c0660/);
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
  assert.equal(pkg.version, "0.8.5");
  assert.match(html, /Sophia v0\.8\.5/);
  assert.match(html, /name="sophia-build"/);
  assert.doesNotMatch(html, /patch notes|run id|pipeline|develop|PR nº|gateway|homologa|dados internos/i);
});

test("referência aprovada navegável no DEV via ?demo=1 sinalizado", async () => {
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  assert.match(app, /get\("demo"\) === "1"/);
  assert.match(app, /state\.mode = "demo"/);
});

test("hero igual à imagem de referência: menu, botões e chips", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  for (const label of ["Identidade visual", "Telas &amp; fluxo", "Cards do Trello",
    "Boas-vindas automáticas", "Notícias do Jornal MAB", "Moderação inteligente", "Níveis &amp; cargos",
    "Convidar a Sophia", "Saiba mais", "Painel de controle", "Entrar com Discord"]) {
    assert.ok(html.includes(label), label);
  }
  assert.ok(html.indexOf("hero-art") < html.indexOf("hero-copy"), "mascote à esquerda");
});

test("página principal inteira igual aos 9 prints", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  for (const label of ["Transforme seu servidor em um lugar fantástico","Notícias que chegam sozinhas","Moderação sem dor de cabeça","Comandos para todo mundo","Identidade visual da Sophia","Premium para Servidores","As telas e o fluxo do usuário","Bora deixar o servidor incrível?","Assistente geek da MAB Geek","sophia-noticias.svg","sophia-moderacao.svg","R$ 335,88","R$ 575,88"]) assert.ok(html.includes(label), label);
  assert.equal((app.match(/\["\/(?:sophia|limpar|ban|ship|enquete|sorteio|perfil|nivel|ranking|cargo|noticia|evento|ajuda|lembrete)/g)||[]).length, 15);
});

test("topo exatamente igual ao print: marca, menu, ações e espaçamento", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  const labels = ["Início","Funcionalidades","Comandos","Premium","Identidade visual","Telas &amp; fluxo","Cards do Trello"];
  let last = html.indexOf('class="brand-name">Sophia');
  assert.ok(last >= 0 && html.includes('class="brand-star"'));
  for (const label of labels) { const at = html.indexOf(`>${label}<`); assert.ok(at > last, label); last = at; }
  assert.ok(html.indexOf('value="pt-BR">PT-BR') > last);
  assert.ok(html.indexOf('data-i18n="Tema"') > html.indexOf('value="pt-BR">PT-BR'));
  assert.ok(html.indexOf('data-i18n="Entrar com Discord"') > html.indexOf('data-i18n="Tema"'));
  assert.match(html, /class="discord-icon"/); assert.doesNotMatch(html, /💬 <span data-i18n="Entrar/);
  assert.match(css, /\.topbar\{height:71px;[^}]*background:#170642;[^}]*1340px[^}]*gap:34px/);
  assert.match(css, /\.brand-name\{font-family:Pacifico[^}]*font-size:31px[^}]*color:#fff/);
  assert.match(css, /\.topmenu\{gap:18px;flex-wrap:nowrap/);
  assert.match(css, /\.topmenu button\{[^}]*text-transform:uppercase[^}]*font-size:14\.5px/);
  assert.match(css, /#loginBtn\{height:44px;[^}]*background:#5865f2[^}]*border-radius:10px/);
});
