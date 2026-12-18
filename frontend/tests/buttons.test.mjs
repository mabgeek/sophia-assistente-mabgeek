import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const app = readFileSync(new URL("../src/app.ts", import.meta.url), "utf8");
const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");

// Atributos apenas de dados/estado (não são controles clicáveis).
const PASSIVE = new Set([
  "data-color", "data-embed", "data-embed-color", "data-nav-sub",
  "data-reaction-emoji", "data-reaction-mode", "data-reaction-role",
  "data-reaction-sim-result", "data-revoke-label", "data-sub-module",
  "data-i18n", "data-i18n-alt", "data-i18n-aria", "data-i18n-content",
  "data-i18n-placeholder",
]);

test("todo controle data-* renderizado tem handler ligado", () => {
  const rendered = new Set(
    [...(app + html).matchAll(/\b(data-[a-z0-9-]+)(?:=|\s|>)/g)].map((m) => m[1]),
  );
  const handled = new Set(
    [...app.matchAll(/\[((?:data-)[a-z0-9-]+)/g)].map((m) => m[1]),
  );
  const broken = [...rendered].filter((a) => !PASSIVE.has(a) && !handled.has(a));
  assert.deepEqual(broken, [], `botões sem handler: ${broken.join(", ")}`);
});

test("Visão geral: Salvar e toggles reais ligados; Registros real ligado", () => {
  assert.match(app, /\[data-overview-save\][\s\S]{0,200}addEventListener\("click"/);
  assert.match(app, /data-config-toggle="\$\{key\}"/);
  assert.match(app, /onOff\("welcome_enabled"/);
  assert.match(app, /onOff\("reaction_roles_enabled"/);
  // bindReal liga a auditoria real (busca/filtro/exportar), não só a demo.
  assert.match(app, /moduleId === "registros"\) bindAudit\(lastAuditRows/);
  // Sem bind duplicado da auditoria demo.
  assert.equal((app.match(/bindAudit\(DEMO_AUDIT/g) ?? []).length, 1);
});

test("0.8.17: nenhum botão da página sem id/data/disabled; chips/cards/cores/pagamento clicam",()=>{
 const all=app+html; const bad=[...all.matchAll(/<button([^>]*)>/g)].filter(m=>!/id=|data-|disabled|\$\{attrs\}|\$\{dis\}/.test(m[1]));
 assert.deepEqual(bad.map(m=>m[0]),[]);
 for(const a of ["data-home-target","data-home-command","data-copy-color","data-payment"]) assert.match(app,new RegExp(`\\[${a}\\]`));
 assert.match(html,/Sophia v0\.8\.26/);
});

test("0.8.17: seções originais de funcionalidades com chips funcionais",()=>{
 for(const t of ["Diversão que mantém a galera por perto","Conversar rende experiência e cargos","Alertas para quem cria conteúdo","Do seu jeito, em cada servidor","Uma comunidade com a sua cara"]) assert.match(html,new RegExp(t));
 assert.ok((html.match(/class="feature/g)??[]).length>=7);
 assert.doesNotMatch(html,/Loritta/i);
});

test("0.8.17: sem seção/menu Identidade visual na página pública",()=>{assert.doesNotMatch(html,/id="identity"|data-nav="identity"/);});

test("0.8.23: chip Painel de controle abre o painel, nao busca comando; rodape sem proposta interna",()=>{
 assert.match(html,/data-home-panel[^>]*data-i18n="Painel de controle"/);
 assert.doesNotMatch(html,/data-home-command="Painel de controle"/);
 assert.match(app,/\[data-home-panel\][\s\S]{0,120}openControlPanel/);
 assert.doesNotMatch(html,/Proposta de telas/);
 assert.match(html,/organizada com sabedoria/);
});

test("0.8.23: CTA final convida a Sophia Bot, nao faz login SSO",()=>{
 assert.match(html,/id="ctaInviteBtn"[^>]*data-i18n="Adicionar a Sophia ao meu servidor/);
 assert.doesNotMatch(html,/ctaLoginBtn/);
 assert.match(app,/#ctaInviteBtn[\s\S]{0,80}addEventListener\("click", invite\)/);
 assert.match(html,/Adicione a Sophia Bot ao seu servidor/);
});
