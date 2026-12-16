"use strict";
const $ = (s, el=document) => el.querySelector(s);
const store = {
  get(k, fallback){ try { return JSON.parse(localStorage.getItem("sophia:"+k)) ?? fallback; } catch { return fallback; } },
  set(k, v){
    localStorage.setItem("sophia:"+k, JSON.stringify(v));
    // Sincroniza com a API do painel quando ela está disponível (backend/panel_api.py).
    if (["roles","tickets","welcome","module"].includes(k)) {
      fetch("/api/state/" + k, {method:"PUT", headers:{"Content-Type":"application/json"},
        body: JSON.stringify({value:v})}).catch(() => {});
    }
  }
};
// Carrega o estado salvo na API (se houver) para o painel abrir atualizado.
fetch("/api/state").then(r => r.ok ? r.json() : {}).then(state => {
  Object.entries(state || {}).forEach(([k,v]) => localStorage.setItem("sophia:"+k, JSON.stringify(v)));
}).catch(() => {});
function toast(msg){ const t=$("#toast"); t.textContent=msg; t.hidden=false; setTimeout(()=>t.hidden=true, 3200); }
function esc(s){ return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }

/* ---------- Página principal ---------- */
const FEATURES = [
  ["🏷️","Cargos por reação","Atribua cargos automaticamente quando usuários reagirem a mensagens. Totalmente personalizável."],
  ["🛡️","Moderação inteligente","Filtro antispam, palavras bloqueadas e logs de moderação em tempo real."],
  ["👋","Boas-vindas","Mensagens de boas-vindas personalizadas para novos membros, com designs divertidos."],
  ["🎟️","Tickets de suporte","Abra e gerencie tickets de suporte direto no Discord, rápido e organizado."],
  ["⏰","Mensagens programadas","Programe anúncios, lembretes e posts para serem enviados automaticamente."],
  ["📊","Estatísticas","Acompanhe membros ativos, mensagens por dia, crescimento e engajamento."]
];
$("#featureCards").innerHTML = FEATURES.map(([i,t,d]) =>
  `<article class="card"><h3>${i} ${t}</h3><p>${d}</p></article>`).join("");

const COMMANDS = [
  ["/cargo","Mostra e gerencia os cargos do membro"],["/ticket","Abre um ticket de suporte"],
  ["/ban","Bane um membro do servidor"],["/silenciar","Silencia um membro por um tempo"],
  ["/boas-vindas","Configura a mensagem de boas-vindas"],["/anuncio","Publica um anúncio formatado"],
  ["/nivel","Mostra o nível e o XP do membro"],["/ajuda","Lista todos os comandos da Sophia"]
];
function renderCommands(q=""){
  const list = COMMANDS.filter(([c,d]) => (c+" "+d).toLowerCase().includes(q.toLowerCase()));
  $("#commandCards").innerHTML = list.length
    ? list.map(([c,d])=>`<article class="card"><h3>${c}</h3><p>${d}</p></article>`).join("")
    : `<article class="card"><h3>Nenhum comando encontrado</h3><p>Tente outra busca.</p></article>`;
}
renderCommands();
$("#commandSearch").addEventListener("input", e => renderCommands(e.target.value));

document.querySelectorAll("[data-nav]").forEach(b => b.addEventListener("click", () => {
  showHome();
  const target = b.dataset.nav;
  document.querySelectorAll(".topmenu button").forEach(x => x.classList.toggle("active", x.dataset.nav===target));
  if (target !== "home") document.getElementById(target)?.scrollIntoView({behavior:"smooth"});
  else window.scrollTo({top:0, behavior:"smooth"});
}));

/* ---------- Login via SSO do Discord ---------- */
if (!(window.SOPHIA_CONFIG || {}).discordClientId) $("#demoBanner").hidden = false;
function login(){
  const cfg = window.SOPHIA_CONFIG || {};
  if (cfg.discordClientId) {
    const url = "https://discord.com/oauth2/authorize?client_id=" + encodeURIComponent(cfg.discordClientId)
      + "&response_type=code&redirect_uri=" + encodeURIComponent(cfg.discordRedirectUri)
      + "&scope=" + encodeURIComponent(cfg.discordScopes || "identify guilds");
    window.location.href = url;
    return;
  }
  // Modo demonstração enquanto o Client ID não é configurado (ver config.js).
  store.set("session", {name:"Rebeca", demo:true});
  chooseServer();
  toast("Login de demonstração: configure o Client ID do Discord em config.js para o SSO real.");
}
function logout(){ store.set("session", null); showHome(); toast("Você saiu do painel."); }
$("#loginBtn").addEventListener("click", login);
document.querySelectorAll("[data-login]").forEach(b => b.addEventListener("click", login));
$("#logoutBtn").addEventListener("click", logout);
$("#addBtn").addEventListener("click", () => toast("O convite do bot será gerado com o Client ID da aplicação Sophia."));

function showHome(){
  $("#homeView").hidden = false; $("#panelView").hidden = true;
  const session = store.get("session", null);
  $("#userChip").hidden = !session; $("#logoutBtn").hidden = !session; $("#loginBtn").hidden = !!session;
  if (session) $("#userChip").textContent = "👋 " + session.name;
}
function enterPanel(){
  $("#homeView").hidden = true; $("#panelView").hidden = false;
  const session = store.get("session", {name:"Rebeca"});
  $("#userChip").hidden = false; $("#userChip").textContent = "👋 " + session.name + " · SSO do Discord";
  $("#logoutBtn").hidden = false; $("#loginBtn").hidden = true;
  openModule(store.get("module", "visao-geral"));
}

/* ---------- Painel: menu lateral esquerdo + funcionalidade à direita ---------- */
const MODULES = [
  ["visao-geral","🏠","Visão geral"],["comunidade","👥","Comunidade"],["moderacao","🛡️","Moderação"],
  ["seguranca","🔒","Segurança"],["suporte","🎧","Suporte"],["conteudo","🎨","Conteúdo"],
  ["engajamento","📈","Engajamento"],["voz","🎙️","Voz"],["registros","🗂️","Registros"],
  ["conta","👤","Conta"],["plano","💳","Plano"]
];
$("#sideMenu").innerHTML = MODULES.map(([id,icon,label]) =>
  `<button data-module="${id}">${icon} ${label}</button>`).join("");
$("#sideMenu").addEventListener("click", e => {
  const btn = e.target.closest("[data-module]"); if (btn) openModule(btn.dataset.module);
});
$("#guildSelect").addEventListener("change", e => toast("Servidor selecionado: " + e.target.value));

function openModule(id){
  store.set("module", id);
  document.querySelectorAll("#sideMenu button").forEach(b => b.classList.toggle("active", b.dataset.module===id));
  $("#workspace").innerHTML = VIEWS[id]();
  BINDS[id]?.();
}
const switchRow = (key,label,desc) => `
  <div class="row" style="background:#f6efff"><span>${label}<small>${desc}</small></span>
  <label class="switch"><input type="checkbox" data-toggle="${key}" ${store.get("toggle:"+key,true)?"checked":""}><span></span></label></div>`;
function bindToggles(){
  document.querySelectorAll("[data-toggle]").forEach(input => input.addEventListener("change", () => {
    store.set("toggle:"+input.dataset.toggle, input.checked);
    toast(input.checked ? "Ativado ✅" : "Desativado");
  }));
}

const VIEWS = {
  "visao-geral": () => `<h2>Visão geral</h2><p class="subtitle">Resumo da comunidade no servidor selecionado.</p>
    <div class="panel-grid">
      <article class="card"><h3>👥 Membros ativos</h3><p class="metric">1.284</p><p>+12% esta semana</p></article>
      <article class="card"><h3>💬 Mensagens hoje</h3><p class="metric">3.412</p><p>+8% vs. ontem</p></article>
      <article class="card"><h3>🎟️ Tickets resolvidos</h3><p class="metric">27</p><p>Tempo médio de 4 min</p></article>
      <article class="card"><h3>🟢 Ativos agora</h3><p class="metric">89</p><p>Em canais de texto e voz</p></article>
    </div>`,
  "comunidade": () => {
    const roles = store.get("roles", [
      {name:"Jogador", emoji:"🎮", color:"#9b5cff", on:true},
      {name:"Criativo", emoji:"🎨", color:"#2dd9c4", on:true},
      {name:"Dev", emoji:"💻", color:"#4d8bff", on:true}]);
    return `<h2>Comunidade · Cargos por reação</h2>
    <p class="subtitle">Configure cargos automáticos quando usuários reagirem a mensagens. Habilite, edite e publique no Discord.</p>
    <div class="panel-grid">
      <article class="card"><h3>Cargos configurados (${roles.length})</h3>
        ${roles.map((r,i)=>`<div class="row" style="background:${r.color}22"><span>${r.emoji} ${esc(r.name)}<small>Cor ${r.color}</small></span>
          <label class="switch"><input type="checkbox" data-role="${i}" ${r.on?"checked":""}><span></span></label></div>`).join("")}
        ${switchRow("unique","Escolha exclusiva (unique)","Apenas um cargo por vez; o anterior é removido automaticamente.")}
        <label>Canal de publicação</label>
        <select class="inline" id="roleChannel"><option>#pegar-cargos</option><option>#boas-vindas</option><option>#customizações</option></select>
        <button class="btn btn-pink" id="saveRoles">Salvar alterações</button>
        <button class="btn btn-discord" id="publishRoles">Publicar no Discord</button>
      </article>
      <article class="card"><h3>Prévia ao vivo — mensagem no Discord</h3>
        <div class="embed"><span class="tag">Sophia · BOT</span><h3>✨ Escolha seu cargo!</h3>
        <p>Reaja para receber um cargo. Você pode escolher apenas 1 cargo por vez.</p>
        <div class="role-btns">${roles.filter(r=>r.on).map(r=>`<button style="background:${r.color}">${r.emoji} ${esc(r.name)}</button>`).join("")}</div>
        <p><small>Clique em um botão para obter/remover seu cargo</small></p></div>
        <p>🦉 <strong>Dica da Sophia:</strong> use nomes curtos e emojis, assim fica mais fácil para a comunidade escolher.</p>
      </article>
    </div>`;
  },
  "moderacao": () => `<h2>Moderação</h2><p class="subtitle">Proteção automática e ações recentes da equipe.</p>
    <div class="panel-grid"><article class="card"><h3>Filtros</h3>
      ${switchRow("antispam","Filtro antispam","Detecta flood e mensagens repetidas.")}
      ${switchRow("links","Bloquear links suspeitos","Remove links fora da lista permitida.")}
      ${switchRow("words","Palavras bloqueadas","12 termos configurados.")}
    </article>
    <article class="card"><h3>Ações recentes</h3>
      <div class="row" style="background:#ffe3f4"><span>⚠️ @tech_user — spam detectado<small>hoje, 14:32 · AutoMod</small></span></div>
      <div class="row" style="background:#e3fff6"><span>✅ Mensagem removida — link suspeito<small>hoje, 13:05 · Sophia</small></span></div>
      <button class="btn btn-pink" data-toast="Histórico completo disponível em Registros.">Ver histórico</button>
    </article></div>`,
  "seguranca": () => `<h2>Segurança</h2><p class="subtitle">Matriz de responsabilidade: usuário × perfil × permissão × menu × funcionalidade.</p>
    <article class="card"><table><tr><th>Perfil</th><th>Menus visíveis</th><th>Pode publicar</th><th>Status</th></tr>
    <tr><td>Administrador</td><td>Todos</td><td>Sim</td><td>Ativo</td></tr>
    <tr><td>Moderador</td><td>Visão geral, Comunidade, Moderação, Suporte, Registros</td><td>Não</td><td>Ativo</td></tr>
    <tr><td>Membro</td><td>Visão geral, Conta</td><td>Não</td><td>Ativo</td></tr></table>
    ${switchRow("mfa","Exigir verificação em duas etapas","Para perfis com permissão de publicação.")}
    </article>`,
  "suporte": () => {
    const tickets = store.get("tickets", [
      {title:"Não consigo pegar o cargo Dev", status:"Aberto"},
      {title:"Dúvida sobre o plano Premium", status:"Respondido"}]);
    return `<h2>Suporte</h2><p class="subtitle">Tickets abertos pela comunidade.</p>
    <div class="panel-grid"><article class="card"><h3>Tickets (${tickets.length})</h3>
      ${tickets.map(t=>`<div class="row" style="background:#f6efff"><span>🎟️ ${esc(t.title)}<small>${esc(t.status)}</small></span></div>`).join("")}
    </article>
    <article class="card"><h3>Abrir ticket de teste</h3>
      <label>Assunto</label><input type="text" id="ticketTitle" placeholder="Descreva o problema">
      <button class="btn btn-pink" id="addTicket">Abrir ticket</button>
    </article></div>`;
  },
  "conteudo": () => `<h2>Conteúdo</h2><p class="subtitle">Mensagens formatadas (embeds) e mensagens programadas.</p>
    <div class="panel-grid"><article class="card"><h3>Nova mensagem programada</h3>
      <label>Título</label><input type="text" id="postTitle" placeholder="Ex.: Live hoje às 20h!">
      <label>Texto</label><textarea id="postBody" rows="4" placeholder="Escreva o anúncio…"></textarea>
      <button class="btn btn-pink" data-toast="Mensagem programada ✅">Programar envio</button>
    </article>
    <article class="card"><h3>Prévia</h3><div class="embed"><span class="tag">Sophia · BOT</span>
      <h3 id="postPreviewTitle">Seu título aqui</h3><p id="postPreviewBody">O texto do anúncio aparece nesta prévia.</p></div>
    </article></div>`,
  "engajamento": () => `<h2>Engajamento</h2><p class="subtitle">Boas-vindas personalizadas, níveis e atividade.</p>
    <div class="panel-grid"><article class="card"><h3>Mensagem de boas-vindas</h3>
      <label>Texto</label><textarea id="welcomeText" rows="3">${esc(store.get("welcome","Bem-vindo(a), {membro}! 🎉 Pegue seus cargos em #pegar-cargos."))}</textarea>
      <button class="btn btn-pink" id="saveWelcome">Salvar alterações</button>
      ${switchRow("levels","Sistema de níveis","XP por mensagem e cargos por nível.")}
    </article>
    <article class="card"><h3>Prévia ao vivo</h3><div class="embed"><span class="tag">Sophia · BOT</span>
      <p id="welcomePreview"></p></div></article></div>`,
  "voz": () => `<h2>Voz</h2><p class="subtitle">Canais de voz e estatísticas de uso.</p>
    <div class="panel-grid">
      <article class="card"><h3>🎙️ Sala principal</h3><p class="metric">23</p><p>membros conectados agora</p></article>
      <article class="card"><h3>🎮 Sala de jogos</h3><p class="metric">11</p><p>membros conectados agora</p></article>
      <article class="card"><h3>⏱️ Tempo em voz (semana)</h3><p class="metric">412h</p><p>+18% vs. semana anterior</p></article>
    </div>`,
  "registros": () => `<h2>Registros</h2><p class="subtitle">Logs e auditoria de ações do bot e do painel.</p>
    <article class="card"><table><tr><th>Quando</th><th>Quem</th><th>Ação</th></tr>
    <tr><td>hoje, 14:32</td><td>AutoMod</td><td>Removeu mensagem com spam</td></tr>
    <tr><td>hoje, 13:05</td><td>Sophia</td><td>Publicou painel de cargos em #pegar-cargos</td></tr>
    <tr><td>hoje, 11:48</td><td>Rebeca</td><td>Atualizou a mensagem de boas-vindas</td></tr></table></article>`,
  "conta": () => `<h2>Conta</h2><p class="subtitle">Perfil conectado via SSO do Discord.</p>
    <article class="card"><h3>👋 ${esc(store.get("session",{name:"Rebeca"}).name)}</h3>
    <p>Servidor principal: <strong>${esc($("#guildSelect").value)}</strong></p>
    ${switchRow("notifications","Notificações do painel","Avisos de tickets e ações de moderação.")}
    <button class="btn btn-ghost" data-toast="Sessão encerrada em todos os dispositivos.">Encerrar outras sessões</button></article>`,
  "plano": () => `<h2>Plano</h2><p class="subtitle">Assinatura da comunidade.</p>
    <div class="panel-grid">
      <article class="card featured"><h3>Plano atual: Premium mensal</h3><p class="price">R$ 29,90<span>/mês</span></p>
      <p>Todos os módulos liberados. Próxima cobrança em 30 dias.</p></article>
      <article class="card"><h3>Premium anual</h3><p class="price">12× R$ 25,90</p>
      <p>Economize trocando para o plano anual.</p>
      <button class="btn btn-pink" data-toast="Troca de plano registrada para confirmação.">Mudar para anual</button></article>
    </div>`
};
const BINDS = {
  "comunidade": () => {
    bindToggles();
    document.querySelectorAll("[data-role]").forEach(input => input.addEventListener("change", () => {
      const roles = store.get("roles", []); roles[+input.dataset.role].on = input.checked;
      store.set("roles", roles); openModule("comunidade");
    }));
    $("#saveRoles").addEventListener("click", () => toast("Alterações salvas ✅"));
    $("#publishRoles").addEventListener("click", () =>
      toast("Painel de cargos publicado em " + $("#roleChannel").value + " 🎉"));
  },
  "moderacao": bindToggles, "seguranca": bindToggles, "conta": bindToggles,
  "engajamento": () => {
    bindToggles();
    const update = () => $("#welcomePreview").textContent =
      $("#welcomeText").value.replace("{membro}", "@novo-membro");
    $("#welcomeText").addEventListener("input", update); update();
    $("#saveWelcome").addEventListener("click", () => {
      store.set("welcome", $("#welcomeText").value); toast("Boas-vindas salvas ✅");
    });
  },
  "suporte": () => $("#addTicket").addEventListener("click", () => {
    const title = $("#ticketTitle").value.trim(); if (!title) return toast("Escreva o assunto do ticket.");
    const tickets = store.get("tickets", []); tickets.unshift({title, status:"Aberto"});
    store.set("tickets", tickets); openModule("suporte"); toast("Ticket aberto 🎟️");
  }),
  "conteudo": () => {
    $("#postTitle").addEventListener("input", e =>
      $("#postPreviewTitle").textContent = e.target.value || "Seu título aqui");
    $("#postBody").addEventListener("input", e =>
      $("#postPreviewBody").textContent = e.target.value || "O texto do anúncio aparece nesta prévia.");
  }
};
document.addEventListener("click", e => {
  const b = e.target.closest("[data-toast]"); if (b) toast(b.dataset.toast);
});

/* Retorno do OAuth2 do Discord (?code=...) — a troca do código por sessão
   acontece no back-end; aqui apenas registramos a chegada e abrimos o painel. */
if (new URLSearchParams(location.search).has("code")) {
  history.replaceState(null, "", location.pathname);
  store.set("session", {name:"Rebeca"});
  chooseServer();
} else if (store.get("session", null)) {
  enterPanel();
} else {
  showHome();
}

/* Necessidades do Sr. Cléo: 3 botões centrais, Entrar só autentica,
   janela de escolha do servidor após o login, tema e idiomas. */
function chooseServer(){ $("#serverModal").hidden = false; }
document.querySelectorAll("[data-server]").forEach(b => b.addEventListener("click", () => {
  $("#guildSelect").value = b.dataset.server;
  store.set("guild", b.dataset.server);
  $("#serverModal").hidden = true;
  enterPanel();
}));
$("#inviteFromModal")?.addEventListener("click", () =>
  toast("Convite do bot: fluxo separado, sem autenticar o usuário."));
$("#learnBtn")?.addEventListener("click", () =>
  document.getElementById("features")?.scrollIntoView({behavior:"smooth"}));
$("#themeBtn")?.addEventListener("click", () => {
  const dark = document.body.classList.toggle("dark");
  store.set("theme", dark ? "dark" : "light");
  $("#themeBtn").textContent = dark ? "☀️" : "🌙";
});
if (store.get("theme", "") === "dark") { document.body.classList.add("dark"); $("#themeBtn").textContent = "☀️"; }
const I18N = {
  pt:{login:"Entrar com Discord",invite:"Convidar a Sophia",learn:"Saiba mais",clientView:"Painel de controle"},
  en:{login:"Log in with Discord",invite:"Invite Sophia",learn:"Learn more",clientView:"Control panel"},
  es:{login:"Entrar con Discord",invite:"Invitar a Sophia",learn:"Saber más",clientView:"Panel de control"}
};
$("#langSelect")?.addEventListener("change", e => {
  const dict = I18N[e.target.value] || I18N.pt;
  document.querySelectorAll("[data-i18n]").forEach(el => el.textContent = dict[el.dataset.i18n]);
  store.set("lang", e.target.value);
});
