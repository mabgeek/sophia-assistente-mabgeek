import test from "node:test";
import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";

test("identidade aprovada usa artes versionadas, sem emoji coruja no hero/marca", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  assert.match(html, /assets\/sophia-hero\.svg/);
  assert.doesNotMatch(html, /class="(?:owl|mascot)">🦉/);
  assert.match(html, /Oi, eu sou a/); assert.match(html, /assets\/sophia-hero\.svg/); assert.match(css, /\.hero-copy \.nome\{font-family:Pacifico/); assert.match(css, /linear-gradient\(160deg,var\(--indigo2\),var\(--indigo\) 70%\)/);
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
  assert.equal(pkg.version, "0.8.30");
  assert.match(html, /Sophia v0\.8\.30/);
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
  for (const label of ["Boas-vindas automáticas", "Notícias do Jornal MAB", "Moderação inteligente", "Níveis &amp; cargos",
    "Convidar a Sophia", "Saiba mais", "Painel de controle", "Entrar com Discord"]) {
    assert.ok(html.includes(label), label);
  }
  assert.ok(html.indexOf("hero-art") < html.indexOf("hero-copy"), "mascote à esquerda");
});

test("página principal inteira igual aos 9 prints", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  for (const label of ["Transforme seu servidor em um lugar fantástico","Notícias que chegam sozinhas","Moderação sem dor de cabeça","Comandos para todo mundo","Premium para Servidores","Bora deixar o servidor incrível?","Assistente geek da MAB Geek","sophia-noticias.svg","sophia-moderacao.svg","R$ 335,88","R$ 575,88"]) assert.ok(html.includes(label), label);
  assert.equal((app.match(/\["\/(?:sophia|limpar|ban|ship|enquete|sorteio|perfil|nivel|ranking|cargo|noticia|evento|ajuda|lembrete)/g)||[]).length, 15);
});

test("topo igual ao protótipo: marca, menu, ações e espaçamento", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  const labels = ["Suporte","Comandos","Daily","Premium","Wiki","Equipe","Fan Arts","Patrocinadores","Lojinha de Sonhos"]; assert.doesNotMatch(html,/data-nav="identity"/);
  let last = html.indexOf('class="logo"');
  assert.ok(last >= 0 && html.includes('class="star"'));
  for (const label of labels) { const at = html.indexOf(`data-i18n="${label}"`); assert.ok(at > last, label); last = at; }
  assert.ok(html.indexOf('value="pt-BR">PT-BR') > last);
  assert.ok(html.indexOf('data-i18n="Tema"') > html.indexOf('value="pt-BR">PT-BR'));
  assert.ok(html.indexOf('data-i18n="Entrar com Discord"') > html.indexOf('data-i18n="Tema"'));
  assert.match(html, /viewBox="0 0 24 18"/); assert.doesNotMatch(html, /💬 <span data-i18n="Entrar/);
  assert.match(css, /\.topnav\{position:sticky;top:0;z-index:40;background:linear-gradient\(90deg,#1597e5/);
  assert.match(css, /\.topnav-in\{width:100%;min-height:66px[^}]*display:grid;grid-template-columns:auto 1fr auto/);
  assert.match(css, /\.logo\{font-family:Pacifico,cursive;font-size:23px/);
  assert.match(css, /\.topnav \.navlinks\{display:flex;gap:18px[^}]*justify-content:center[^}]*align-items:center\}/);
  assert.match(css, /\.topnav \.navlinks a\{[^}]*font-size:12px[^}]*text-transform:uppercase[^}]*text-decoration:none/);
  assert.match(html, /styles\.css\?v=0\.8\.30/);
  for (const href of ["#support","#commands","#daily","#plans","#wiki","#team","#fan-arts","#sponsors","#dream-shop"]) assert.ok(html.includes(`href="${href}"`), href);
  // sem pill no INÍCIO, PT-BR com chevron, Sair escondido deslogado
  assert.match(css, /\.topnav \.navlinks a\.active\{background:none[^}]*text-decoration:none/);
  assert.doesNotMatch(html, /data-nav="inicio" class="active"/);
  assert.match(css, /\.lang-select\{[^}]*background-image:url\("data:image\/svg\+xml/);
  assert.match(css, /\.topnav \[hidden\]\{display:none!important\}/);
  assert.match(html, /id="logoutBtn"[^>]*hidden/);
  assert.match(css, /\.btn-discord\{background:#5865f2[^}]*border-radius:9px[^}]*padding:7px 14px[^}]*box-shadow:0 3px 0 #3b45b8[^}]*min-height:34px/);
});

test("0.8.8 fiel ao protótipo: medidas, cores claras e artes exatas sem crop", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  // seções claras do protótipo, não o fundo escuro inventado na 0.8.6
  assert.doesNotMatch(html, /ref-section|ref-card|ref-split/);
  assert.match(css, /body\.dark #homeView\{background:#17102e;color:#f3efff\}/);
  assert.match(css, /body\.dark \.cmd-card,body\.dark \.id-card,body\.dark \.passo,body\.dark \.tcard\{background:#241a4d;border-color:#3d2f73/);
  assert.match(css, /body\.dark \.wave path\{fill:#17102e\}/);
  assert.match(css, /section\.bloco\{max-width:1120px;margin:0 auto;padding:56px 20px 10px/);
  assert.match(css, /\.bloco h2\{font-size:clamp\(30px,4\.4vw,44px\);color:var\(--violet-d\);text-align:center/);
  assert.match(css, /\.hero-in\{[^}]*max-width:1240px[^}]*grid-template-columns:minmax\(300px,460px\) 1fr;gap:24px[^}]*padding:34px 20px 0/);
  assert.match(css, /\.feature\{display:grid;grid-template-columns:1fr 1fr;gap:36px;align-items:center;padding:38px 0/);
  assert.match(css, /\.cmd-grid\{[^}]*repeat\(auto-fill,minmax\(min\(240px,100%\),1fr\)\);gap:14px/);
  assert.match(css, /\.plan-grid\{[^}]*max-width:1080px/);
  assert.match(css, /\.passo\{[^}]*width:300px/);
  assert.match(css, /\.cta-box\{background:linear-gradient\(135deg,var\(--violet\),var\(--magenta\)\);border-radius:30px[^}]*padding:48px 24px/);
  assert.match(css, /footer\{background:var\(--indigo\);color:#cfc6ff;text-align:center;padding:30px 20px/);
  // artes exatas do protótipo (bytes originais); hero vertical 1120x2240 no card 23/38 do protótipo, notícias/moderação contain sem crop
  for (const [name, size] of [["sophia-hero.svg", 593656], ["sophia-noticias.svg", 480889], ["sophia-moderacao.svg", 407495]]) {
    assert.equal((await stat(new URL(`../assets/${name}`, import.meta.url))).size, size, name);
    assert.ok(html.includes(`assets/${name}`), name);
  }
  assert.doesNotMatch(html, /sophia-hero-referencia/);
  assert.match(css, /\.hero-art img\{width:100%;height:min\(640px,78vh\);object-fit:cover;object-position:center top;border-radius:28px 28px 0 0/);
  assert.match(css, /\.f-art img\{[^}]*aspect-ratio:1;object-fit:contain/);
  assert.doesNotMatch(css.slice(css.indexOf(".f-art img")), /\.f-art img\{[^}]*object-fit:cover/);
  // badges e onda do hero, ordem das seções do protótipo
  for (const label of ["Bot para Discord", "★ Assistente da MAB Geek", 'class="wave"', 'class="doodles"']) assert.ok(html.includes(label), label);
  const order = ["Transforme seu servidor", "Diversão que mantém", "Comandos para todo mundo", "Premium para Servidores", "Bora deixar o servidor incrível?"];
  assert.doesNotMatch(html, /id="flow"|id="trello-cards"|data-nav="flow"|data-nav="trello-cards"|As telas e o fluxo|Cards sugeridos para o Trello/);
  let last = -1;
  for (const label of order) { const at = html.indexOf(label); assert.ok(at > last, label); last = at; }
});

test("0.8.14: selo sem esticar, painel oculto no público, paleta legível, demo só explícita", async () => {
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  const app = await readFile(new URL("../src/app.ts", import.meta.url), "utf8");
  // [hidden] global vence #panelView{display:grid}: painel não vaza no público
  assert.match(css, /\[hidden\]\{display:none!important\}/);
  // selo b2 sem top+bottom simultâneos (regra antiga .b2{top:16%} esticava)
  assert.match(css, /\.badge-float\.b2\{top:auto;bottom:28px;right:-16px\}/);
  assert.match(css, /\.badge-float\.b1\{top:26px;bottom:auto;left:-14px\}/);
  assert.match(css, /\.badge-float\{width:max-content;[^}]*white-space:nowrap/);
  // paleta em coluna: nome sobre o hex, sem corte
  assert.match(css, /\.swatch\{flex-direction:column;align-items:flex-start;justify-content:flex-end;[^}]*min-height:72px/);
  assert.match(css, /\.swatches\{grid-template-columns:repeat\(3,minmax\(0,1fr\)\)\}/);
  // sem back-end = público somente leitura; demo só com ?demo=1
  assert.match(app, /Demonstração só com \?demo=1 explícito/);
  assert.doesNotMatch(app, /protótipo estático\): demonstração sinalizada/);
  assert.doesNotMatch(app, /authUnavailableDemo/);
  // EN/ES: nenhum toast hardcoded em PT
  assert.doesNotMatch(app, /toast\("/);
  assert.match(app, /toast\(t\(fallback\)\)/);
  // persistência tema/idioma: contrato com sessão+CSRF, sem localStorage
  assert.match(app, /state\.mode !== "auth"\) return;/);
  assert.doesNotMatch(app, /localStorage\.|sessionStorage\./);
});

test("0.8.15: hero sem grid antigo, onda sobreposta, tema e paleta hex", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  // reset da regra antiga .hero{display:grid;1.15fr .85fr} que espremia a coluna
  assert.match(css, /\.hero\{display:block;grid-template-columns:none;padding:0;border-radius:0\}/);
  assert.match(css, /\.hero-in\{width:100%;grid-template-columns:minmax\(300px,460px\) minmax\(0,1fr\)\}/);
  // título Pacifico sem margem negativa (não corta) e em uma linha
  assert.match(css, /\.hero-copy \.nome\{margin:0;[^}]*white-space:nowrap/);
  // onda sobreposta à base do hero, largura total, acima da arte e abaixo dos selos
  assert.match(css, /\.wave\{position:relative;z-index:1;width:100%;height:56px;margin-top:-56px/);
  assert.match(css, /body\.dark \.wave path\{fill:#17102e\}/);
  assert.match(css, /body\.light \.wave path\{fill:#fbfaff\}/);
  // tema consistente nos dois modos
  assert.match(css, /body\.dark \.tipo-ex span\{color:#c9c2e8!important\}/);
  assert.match(css, /body\.dark \.plan-card,body\.light \.plan-card\{background:var\(--dash-card\);color:#fff\}/);
  // seção Identidade visual removida da página pública (0.8.17)
  assert.doesNotMatch(html, /id="identity"|data-nav="identity"|class="sw-hex"/);
});

test("0.8.27: cada seção com arte única no estilo megafone, sem repetir identidade/noticias", async () => {
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const arts = [...html.matchAll(/class="f-art"><img src="assets\/(sophia-[^"]+\.svg)"/g)].map(m=>m[1]);
  assert.deepEqual(arts, ["sophia-noticias.svg","sophia-moderacao.svg","sophia-diversao.svg","sophia-xp.svg","sophia-alertas.svg","sophia-customizacao.svg","sophia-comunidade.svg"]);
  assert.equal(new Set(arts).size, arts.length);
  for (const name of arts) assert.ok((await stat(new URL(`../assets/${name}`, import.meta.url))).size > 10000, name);
});

test("0.8.30: header compacto até 1600px, botão ES sem corte a 1536px", async () => {
  const css = await readFile(new URL("../styles.css", import.meta.url), "utf8");
  assert.match(css, /@media\(max-width:1600px\)\{\.topnav-in\{gap:10px;padding:0 12px\}/);
  assert.match(css, /\.topnav \.navlinks\{gap:10px;min-width:0\}/);
  assert.match(css, /\.btn-discord\{font-size:12\.5px;padding:7px 10px;gap:6px\}/);
});
