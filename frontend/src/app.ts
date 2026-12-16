/**
 * Telas da Sophia (identidade aprovada pelo Sr. Cléo) em TypeScript.
 *
 * Jornada aprovada: página principal com 3 botões centrais — rosa
 * "Convidar a Sophia" (convite, fluxo separado), verde "Saiba mais" e roxo
 * "Painel de controle" → SSO do Discord se deslogado → janela de escolha
 * dos servidores do usuário autenticado → janela do cliente daquele
 * servidor. "Entrar com Discord" é só autenticação, nunca convite.
 *
 * Integração real pelo contrato de docs/backend-frontend.md (bootstrap,
 * módulos por guild_id, estado/breadcrumb no servidor, CSRF nas escritas).
 * Sem back-end alcançável (hospedagem estática do protótipo), entra em
 * modo demonstração sinalizado, com dados de exemplo só em memória —
 * nada de sessão/estado/formulário em localStorage/sessionStorage.
 */

import {
  ApiError,
  LOGIN_PATH,
  SophiaApi,
  type BreadcrumbItem,
  type ComunidadeData,
  type ContaData,
  type EngajamentoData,
  type FrontendBootstrap,
  type LocalePreference,
  type ModuleDataById,
  type ModuleEnvelope,
  type ModuleId,
  type PlanoData,
  type RegistrosData,
  type SegurancaData,
  type ThemePreference,
  type VisaoGeralData,
} from "./api.js";
import type { PanelGuild, ReactionRoleMode } from "./index.js";

const api = new SophiaApi();

function $<T extends HTMLElement = HTMLElement>(selector: string): T {
  const el = document.querySelector<T>(selector);
  if (!el) throw new Error(`Elemento não encontrado: ${selector}`);
  return el;
}

function esc(value: unknown): string {
  return String(value ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c] ?? c,
  );
}

let toastTimer: number | undefined;
function toast(message: string): void {
  const el = $("#toast");
  el.textContent = message;
  el.hidden = false;
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => (el.hidden = true), 3600);
}

/* ---------------- Estado da tela (só em memória) ---------------- */

type Mode = "loading" | "public" | "demo" | "auth";

interface DemoRole { name: string; emoji: string; color: string; on: boolean }
interface DemoState {
  loggedIn: boolean;
  roles: DemoRole[];
  tickets: Array<{ title: string; status: string }>;
  welcome: string;
  toggles: Record<string, boolean>;
}

const state = {
  mode: "loading" as Mode,
  bootstrap: null as FrontendBootstrap | null,
  guilds: [] as PanelGuild[],
  selectedGuildId: null as string | null,
  currentModule: "visao-geral" as ModuleId,
  readOnly: false,
  demo: {
    loggedIn: false,
    roles: [
      { name: "Jogador", emoji: "🎮", color: "#9b5cff", on: true },
      { name: "Criativo", emoji: "🎨", color: "#2dd9c4", on: true },
      { name: "Dev", emoji: "💻", color: "#4d8bff", on: true },
    ],
    tickets: [
      { title: "Não consigo pegar o cargo Dev", status: "Aberto" },
      { title: "Dúvida sobre o plano Premium", status: "Respondido" },
    ],
    welcome: "Bem-vindo(a), {membro}! 🎉 Pegue seus cargos em #pegar-cargos.",
    toggles: {},
  } as DemoState,
};

const DEMO_GUILDS: PanelGuild[] = [
  {
    id: "demo-mab-geek", name: "MAB GEEK", icon_url: null, owner: true,
    permissions: "8", can_manage: true, sophia_present: true, config: null,
  },
  {
    id: "demo-testes", name: "Comunidade de testes", icon_url: null,
    owner: false, permissions: "32", can_manage: true,
    sophia_present: true, config: null,
  },
  {
    id: "demo-novo", name: "Novo servidor", icon_url: null, owner: true,
    permissions: "8", can_manage: true, sophia_present: false, config: null,
  },
];

const MODULES: Array<{ id: ModuleId; icon: string; label: string }> = [
  { id: "visao-geral", icon: "🏠", label: "Visão geral" },
  { id: "comunidade", icon: "👥", label: "Comunidade" },
  { id: "moderacao", icon: "🛡️", label: "Moderação" },
  { id: "seguranca", icon: "🔒", label: "Segurança" },
  { id: "suporte", icon: "🎧", label: "Suporte" },
  { id: "conteudo", icon: "🎨", label: "Conteúdo" },
  { id: "engajamento", icon: "📈", label: "Engajamento" },
  { id: "voz", icon: "🎙️", label: "Voz" },
  { id: "registros", icon: "🗂️", label: "Registros" },
  { id: "conta", icon: "👤", label: "Conta" },
  { id: "plano", icon: "💳", label: "Plano" },
];

/* ---------------- Página principal ---------------- */

const FEATURES: Array<[string, string, string]> = [
  ["🏷️", "Cargos por reação", "Atribua cargos automaticamente quando usuários reagirem a mensagens. Totalmente personalizável."],
  ["🛡️", "Moderação inteligente", "Filtro antispam, palavras bloqueadas e logs de moderação em tempo real."],
  ["👋", "Boas-vindas", "Mensagens de boas-vindas personalizadas para novos membros, com designs divertidos."],
  ["🎟️", "Tickets de suporte", "Abra e gerencie tickets de suporte direto no Discord, rápido e organizado."],
  ["⏰", "Mensagens programadas", "Programe anúncios, lembretes e posts para serem enviados automaticamente."],
  ["📊", "Estatísticas", "Acompanhe membros ativos, mensagens por dia, crescimento e engajamento."],
];

const COMMANDS: Array<[string, string]> = [
  ["/cargo", "Mostra e gerencia os cargos do membro"],
  ["/ticket", "Abre um ticket de suporte"],
  ["/ban", "Bane um membro do servidor"],
  ["/silenciar", "Silencia um membro por um tempo"],
  ["/boas-vindas", "Configura a mensagem de boas-vindas"],
  ["/anuncio", "Publica um anúncio formatado"],
  ["/nivel", "Mostra o nível e o XP do membro"],
  ["/ajuda", "Lista todos os comandos da Sophia"],
];

function renderHome(): void {
  $("#featureCards").innerHTML = FEATURES.map(
    ([icon, title, desc]) =>
      `<article class="card"><h3>${icon} ${esc(title)}</h3><p>${esc(desc)}</p></article>`,
  ).join("");
  renderCommands("");
}

function renderCommands(query: string): void {
  const list = COMMANDS.filter(([cmd, desc]) =>
    `${cmd} ${desc}`.toLowerCase().includes(query.toLowerCase()),
  );
  $("#commandCards").innerHTML = list.length
    ? list.map(([cmd, desc]) => `<article class="card"><h3>${esc(cmd)}</h3><p>${esc(desc)}</p></article>`).join("")
    : `<article class="card"><h3>Nenhum comando encontrado</h3><p>Tente outra busca.</p></article>`;
}

function showHome(): void {
  $("#homeView").hidden = false;
  $("#panelView").hidden = true;
  $("#serverModal").hidden = true;
  refreshAuthChrome();
}

function refreshAuthChrome(): void {
  const user = state.bootstrap?.user;
  const loggedIn = state.mode === "auth" || (state.mode === "demo" && state.demo.loggedIn);
  const chip = $("#userChip");
  chip.hidden = !loggedIn;
  $("#logoutBtn").hidden = !loggedIn;
  $("#loginBtn").hidden = loggedIn;
  if (state.mode === "auth" && user) {
    chip.innerHTML = user.avatar_url
      ? `<img class="chip-avatar" src="${esc(user.avatar_url)}" alt=""> ${esc(user.display_name)}`
      : `👋 ${esc(user.display_name)}`;
  } else if (loggedIn) {
    chip.textContent = "👋 Rebeca (demonstração)";
  }
  $("#demoBanner").hidden = state.mode !== "demo";
}

/* ---------------- Login, convite e escolha do servidor ---------------- */

function login(): void {
  if (state.mode === "demo") {
    state.demo.loggedIn = true;
    refreshAuthChrome();
    chooseServer();
    toast("Login de demonstração — sem acesso real ao Discord.");
    return;
  }
  // Só autenticação (identify guilds); o back-end cuida do OAuth2.
  window.location.href = LOGIN_PATH;
}

function invite(): void {
  const url = state.bootstrap?.invite_url;
  if (url) {
    window.open(url, "_blank", "noopener");
    return;
  }
  toast(
    state.mode === "demo"
      ? "Convite do bot: fluxo separado do login (demonstração)."
      : "Entre com o Discord para gerar o convite da Sophia — convidar é um fluxo separado do login.",
  );
}

/** Botão roxo "Painel de controle": SSO se deslogado → escolha do servidor. */
function openControlPanel(): void {
  if (state.mode === "auth" || (state.mode === "demo" && state.demo.loggedIn)) {
    chooseServer();
  } else {
    login();
  }
}

const favoriteGuilds = new Set<string>();

function chooseServer(): void {
  const list = $("#serverList");
  const configurable = state.guilds.filter((g) => g.sophia_present).length;
  if (!state.guilds.length) {
    list.innerHTML = `<p>Você ainda não administra nenhum servidor. Convide a Sophia para um servidor seu para começar.</p>`;
  } else {
    // Cards em 2 colunas: ícone, nome, papel, favorito e ação — referência
    // visual enviada pela Rebeca, com identidade própria da Sophia.
    list.innerHTML = `
      <p class="server-count">${configurable} servidor(es) configurável(is) de ${state.guilds.length} no total</p>
      <div class="server-grid">${state.guilds.map((guild) => `
        <article class="server-card">
          <button class="fav-star" data-favorite-guild="${esc(guild.id)}"
            aria-label="Favoritar ${esc(guild.name)}" aria-pressed="${favoriteGuilds.has(guild.id)}">${favoriteGuilds.has(guild.id) ? "★" : "☆"}</button>
          ${guild.icon_url ? `<img class="server-icon" src="${esc(guild.icon_url)}" alt="">` : `<span class="server-icon" aria-hidden="true">🦉</span>`}
          <strong>${esc(guild.name)}</strong>
          <small>${guild.owner ? "Dono" : "Administrador"} · ${guild.sophia_present ? "Sophia ativa" : "Sophia ainda não está aqui"}</small>
          ${guild.sophia_present
            ? `<button class="btn btn-pink" data-enter-guild="${esc(guild.id)}">Configurar</button>`
            : `<button class="btn btn-ghost" data-invite-guild="${esc(guild.id)}">Convidar a Sophia</button>`}
        </article>`).join("")}</div>`;
  }
  $("#serverModal").hidden = false;
}

async function enterGuild(guildId: string): Promise<void> {
  const guild = state.guilds.find((g) => g.id === guildId);
  if (!guild?.sophia_present) {
    toast("A Sophia ainda não está neste servidor — convide-a primeiro.");
    return;
  }
  state.selectedGuildId = guildId;
  $("#serverModal").hidden = true;
  $("#homeView").hidden = true;
  $("#panelView").hidden = false;
  refreshAuthChrome();
  renderGuildSelect();
  if (state.mode === "auth") {
    try {
      const saved = await api.saveState({
        selected_guild_id: guildId,
        current_module_id: state.currentModule,
      });
      renderBreadcrumb(saved.breadcrumb);
    } catch (error) {
      handleApiError(error, "Não foi possível salvar o servidor selecionado.");
    }
  }
  await openModule(state.currentModule);
}

function renderGuildSelect(): void {
  const select = $<HTMLSelectElement>("#guildSelect");
  select.innerHTML = state.guilds
    .filter((g) => g.sophia_present)
    .map((g) => `<option value="${esc(g.id)}" ${g.id === state.selectedGuildId ? "selected" : ""}>${esc(g.name)}</option>`)
    .join("");
}

function renderBreadcrumb(items: BreadcrumbItem[]): void {
  const nav = $("#breadcrumb");
  nav.innerHTML = items.map((item, index) => {
    const label = item.current
      ? `<span aria-current="page">${esc(item.label)}</span>`
      : `<button data-breadcrumb="${esc(item.id)}">${esc(item.label)}</button>`;
    return `${index ? '<span aria-hidden="true">›</span>' : ""}${label}`;
  }).join("");
}

function handleApiError(error: unknown, fallback: string): void {
  if (error instanceof ApiError) {
    if (error.status === 401) {
      // Sessão perdida: descartar edição não salva e voltar ao público.
      state.mode = "public";
      state.bootstrap = null;
      state.readOnly = true;
      showHome();
      toast("Sessão encerrada. Alterações não salvas foram descartadas; entre de novo com o Discord.");
      return;
    }
    if (error.status === 403) state.readOnly = true;
    toast(error.message);
    return;
  }
  toast(fallback);
}

/* ---------------- Painel: menu lateral + módulo à direita ---------------- */

/** Seções futuras do menu (equivalentes Sophia das referências visuais,
 * identidade própria). Sem back-end ainda: abrem estado vazio honesto. */
const EXTRA_SECTIONS: Array<{ title: string; items: Array<[string, string, string]> }> = [
  { title: "Sua conta", items: [
    ["seus-servidores", "🗂️", "Seus servidores"],
    ["premium-pessoal", "💎", "Premium pessoal"],
    ["sophia-de-bolso", "📱", "Sophia de Bolso"],
  ]},
  { title: "Estrelas da Sophia", items: [
    ["lojinha", "🛍️", "Lojinha de Estrelas"],
    ["recompensa-diaria", "🎁", "Recompensa diária"],
  ]},
  { title: "Personalização", items: [
    ["notificacoes", "🔔", "Notificações"],
    ["layout-perfil", "🎨", "Layout do perfil"],
    ["background-perfil", "🖼️", "Background do perfil"],
    ["insignias", "🏅", "Insígnias"],
    ["colecoes", "🧺", "Coleções"],
    ["predefinicoes-perfil", "✨", "Predefinições de perfil"],
    ["lojinha-itens", "🧸", "Lojinha de itens"],
    ["mascotes", "🦉", "Mascotes da Sophia"],
  ]},
  { title: "Comunidade", items: [
    ["par-ideal", "💞", "Par ideal"],
    ["reputacoes", "⭐", "Reputações"],
    ["chaves-api", "🔑", "Chaves de API"],
    ["diretrizes", "📜", "Diretrizes da comunidade"],
  ]},
];

function renderSideMenu(): void {
  const modules = MODULES.map(
    (m) => `<button data-module="${m.id}" class="${m.id === state.currentModule ? "active" : ""}">${m.icon} ${esc(m.label)}</button>`,
  ).join("");
  const extras = EXTRA_SECTIONS.map((section) => `
    <p class="side-section">${esc(section.title)}</p>
    ${section.items.map(([id, icon, label]) =>
      `<button data-extra="${id}">${icon} ${esc(label)}</button>`).join("")}`).join("");
  $("#sideMenu").innerHTML = modules + extras;
}

function openExtra(id: string, label: string): void {
  if (id === "seus-servidores") { chooseServer(); return; }
  if (id === "premium-pessoal") { void openModule("plano"); return; }
  renderSideMenu();
  $("#workspace").innerHTML = `<h2>${esc(label)}</h2>
    <p class="subtitle">Em breve na Sophia, com identidade própria.</p>
    <article class="card"><h3>🚧 Em construção</h3>
    <p>Esta seção faz parte do plano de funcionalidades (matriz em
    docs/frontend-telas-sophia.md), priorizada depois do núcleo vendável
    de janeiro. Nenhum dado fictício é exibido aqui.</p></article>`;
}

async function openModule(moduleId: ModuleId): Promise<void> {
  state.currentModule = moduleId;
  renderSideMenu();
  const workspace = $("#workspace");
  const label = MODULES.find((m) => m.id === moduleId)?.label ?? moduleId;

  if (state.mode === "demo") {
    renderBreadcrumb([
      { id: "inicio", label: "Início", path: "/", current: false },
      { id: "painel-de-controle", label: "Painel de controle", path: "/painel", current: false },
      { id: "servidor", label: selectedGuildName(), path: "/painel", current: false },
      { id: moduleId, label, path: "/painel", current: true },
    ]);
    workspace.innerHTML = demoView(moduleId);
    bindDemo(moduleId);
    return;
  }

  if (!state.selectedGuildId) {
    workspace.innerHTML = `<h2>${esc(label)}</h2><p class="subtitle">Escolha um servidor para continuar.</p>`;
    return;
  }
  workspace.innerHTML = `<h2>${esc(label)}</h2><p class="subtitle">Carregando dados do servidor…</p>`;
  try {
    const envelope = await api.module(state.selectedGuildId, moduleId);
    state.readOnly = false;
    renderBreadcrumb(envelope.breadcrumb);
    workspace.innerHTML = realView(moduleId, envelope);
    bindReal(moduleId, envelope);
  } catch (error) {
    if (error instanceof ApiError && error.status === 403) {
      state.readOnly = true;
      workspace.innerHTML = `<h2>${esc(label)}</h2>
        <article class="card"><h3>Somente leitura</h3>
        <p>${esc(error.message)} Você precisa ser dono, Administrador ou ter
        Gerenciar servidor neste servidor, com a Sophia presente.</p></article>`;
      return;
    }
    handleApiError(error, "Não foi possível carregar o módulo.");
    if (state.mode === "auth") {
      workspace.innerHTML = `<h2>${esc(label)}</h2><article class="card"><p>Não foi possível carregar agora. Tente de novo em instantes.</p></article>`;
    }
  }
}

function selectedGuildName(): string {
  return state.guilds.find((g) => g.id === state.selectedGuildId)?.name ?? "Servidor";
}

function emptyState(label: string, reason?: string): string {
  return `<h2>${esc(label)}</h2><p class="subtitle">Em breve neste servidor.</p>
    <article class="card"><h3>🚧 Módulo em construção</h3>
    <p>${esc(reason ?? "Módulo ainda sem back-end; nenhum dado real a exibir.")}</p>
    <p>Assim que o back-end liberar, os dados reais aparecem aqui — sem métricas fictícias.</p></article>`;
}

function realView<M extends ModuleId>(
  moduleId: M,
  envelope: ModuleEnvelope<ModuleDataById[M]>,
): string {
  const label = envelope.module.label;
  const data = envelope.data;
  if (data === null) return emptyState(label, envelope.reason);
  switch (moduleId) {
    case "visao-geral": {
      const d = data as VisaoGeralData;
      return `<h2>Visão geral</h2><p class="subtitle">Resumo real de ${esc(d.guild.name)}.</p>
        <div class="panel-grid">
          <article class="card"><h3>🏷️ Painéis de cargos por reação</h3><p class="metric">${d.reaction_role_panels_total}</p></article>
          <article class="card"><h3>🔘 Botões de cargo</h3><p class="metric">${d.button_role_bindings_total}</p></article>
          <article class="card"><h3>⚙️ Configuração</h3>
            <p>Prefixo <strong>${esc(d.config.prefix)}</strong> · Sophia ${d.config.active ? "ativa" : "inativa"}</p>
            <p>Boas-vindas ${d.config.welcome_enabled ? "ligadas" : "desligadas"} ·
               Cargos por reação ${d.config.reaction_roles_enabled ? "ligados" : "desligados"}</p></article>
        </div>`;
    }
    case "comunidade": {
      const d = data as ComunidadeData;
      const panels = d.reaction_role_panels.length
        ? d.reaction_role_panels.map((panel) => `
          <div class="row" style="background:#f6efff">
            <span>${esc(panel.title)}<small>modo ${esc(panel.mode)} · ${panel.pairs.length} par(es) · ${panel.message_id ? "publicado" : "não publicado"}</small></span>
            <button class="btn btn-pink" data-publish-panel="${esc(panel.id)}" ${state.readOnly ? "disabled" : ""}>Publicar</button>
          </div>
          <p>${panel.pairs.map((p) => `${esc(p.emoji)} ${esc(p.label)}`).join(" · ")}</p>`).join("")
        : "<p>Nenhum painel de cargos por reação ainda. Crie o primeiro ao lado.</p>";
      return `<h2>Comunidade · Cargos por reação</h2>
        <p class="subtitle">Painéis reais deste servidor. No modo <em>unique</em>, escolher um cargo remove os outros do painel.</p>
        <div class="panel-grid">
          <article class="card"><h3>Painéis (${d.reaction_role_panels.length})</h3>${panels}
            ${switchRow("reaction_roles_enabled", "Cargos por reação", "Liga/desliga os painéis neste servidor.", d.reaction_roles_enabled)}
            ${switchRow("button_roles_enabled", "Botões de cargo", "Liga/desliga os botões de cargo.", d.button_roles_enabled)}
          </article>
          <article class="card"><h3>Novo painel</h3>
            <label>Título</label><input type="text" id="panelTitle" placeholder="Ex.: Escolha seu cargo!">
            <label>Canal de publicação</label><select class="inline" id="panelChannel"></select>
            <label>Emoji</label><input type="text" id="panelEmoji" placeholder="🎮">
            <label>Cargo</label><select class="inline" id="panelRole"></select>
            <label>Modo</label><select class="inline" id="panelMode">
              <option value="unique" selected>unique — escolha exclusiva</option>
              <option value="normal">normal</option><option value="binding">binding</option>
              <option value="verify">verify</option><option value="drop">drop</option>
              <option value="reversed">reversed</option></select>
            <button class="btn btn-pink" id="createPanel" ${state.readOnly ? "disabled" : ""}>Criar painel</button>
          </article>
        </div>`;
    }
    case "seguranca": {
      const d = data as SegurancaData;
      return `<h2>Segurança</h2><p class="subtitle">Quem pode administrar este servidor no painel.</p>
        <article class="card">
          <p>🔒 Acesso: <strong>dono, Administrador ou Gerenciar servidor</strong>, com a Sophia presente (${d.sophia_present ? "sim" : "não"}).</p>
          <p>🛡️ Escritas exigem CSRF da sessão: <strong>${d.csrf_required_for_writes ? "sim" : "não"}</strong>. Sem sessão ou sem permissão, o painel fica somente leitura.</p>
          <p>Sessão persistente rolante de 7 dias no servidor; tokens do Discord nunca vão para o navegador.</p>
        </article>`;
    }
    case "engajamento": {
      const d = data as EngajamentoData;
      return `<h2>Engajamento</h2><p class="subtitle">Boas-vindas e despedida reais deste servidor.</p>
        <div class="panel-grid">
          <article class="card"><h3>Mensagem de boas-vindas</h3>
            ${switchRow("welcome_enabled", "Boas-vindas ligadas", "Publica o embed quando alguém entra.", d.welcome_enabled)}
            <label>Título</label><input type="text" id="welcomeTitle" value="${esc(d.welcome_title)}">
            <label>Texto</label><textarea id="welcomeText" rows="3">${esc(d.welcome_description)}</textarea>
            <button class="btn btn-pink" id="saveWelcome" ${state.readOnly ? "disabled" : ""}>Salvar alterações</button>
            <p><small>Só persiste o que for salvo; edição não salva é perdida ao perder a sessão.</small></p>
          </article>
          <article class="card"><h3>Prévia ao vivo</h3>
            <div class="embed"><span class="tag">Sophia · BOT</span>
            <h3 id="welcomePreviewTitle"></h3><p id="welcomePreview"></p></div>
            <p>Despedida: ${d.farewell_enabled ? "ligada" : "desligada"} — ${esc(d.farewell_title)}</p>
          </article>
        </div>`;
    }
    case "registros": {
      const d = data as RegistrosData;
      const rows = d.events.length
        ? d.events.map((e) => `<tr><td>${esc(e.occurred_at.slice(0, 16).replace("T", " "))}</td><td>${esc(e.actor_name)}</td><td>${esc(e.action)}</td></tr>`).join("")
        : `<tr><td colspan="3">Nenhum evento de auditoria neste servidor ainda.</td></tr>`;
      return `<h2>Registros</h2><p class="subtitle">Auditoria real deste servidor (últimos 50).</p>
        <article class="card"><table><tr><th>Quando</th><th>Quem</th><th>Ação</th></tr>${rows}</table></article>`;
    }
    case "conta": {
      const d = data as ContaData;
      const user = d.user ?? state.bootstrap?.user;
      const expires = state.bootstrap?.session.expires_at;
      return `<h2>Conta</h2><p class="subtitle">Perfil conectado via SSO do Discord.</p>
        <article class="card"><h3>👋 ${esc(user?.display_name ?? "Usuário")}</h3>
        <p>@${esc(user?.username ?? "")} · Servidor atual: <strong>${esc(d.guild_name)}</strong></p>
        ${expires ? `<p>Sessão rolante válida até ${esc(expires.slice(0, 16).replace("T", " "))} (renova a cada uso).</p>` : ""}
        <button class="btn btn-ghost" id="logoutFromConta">Sair</button></article>`;
    }
    case "plano": {
      const d = data as PlanoData;
      const cards = d.catalog.map((plan) => `
        <article class="card"><h3>${esc(plan.label)}</h3>
        <p class="price">${plan.installments ? `${plan.installments}× ` : ""}R$ ${esc(plan.price_brl.replace(".", ","))}<span>/mês</span></p></article>`).join("");
      return `<h2>Plano</h2><p class="subtitle">Assinatura da comunidade.</p>
        <article class="card"><p>Este servidor ainda não tem assinatura ativa.</p></article>
        <div class="panel-grid">${cards}</div>`;
    }
    default:
      return emptyState(label, envelope.reason);
  }
}

function switchRow(key: string, label: string, desc: string, checked: boolean): string {
  return `<div class="row" style="background:#f6efff"><span>${esc(label)}<small>${esc(desc)}</small></span>
    <label class="switch"><input type="checkbox" data-config-toggle="${esc(key)}" ${checked ? "checked" : ""} ${state.readOnly ? "disabled" : ""}><span></span></label></div>`;
}

function bindReal<M extends ModuleId>(
  moduleId: M,
  envelope: ModuleEnvelope<ModuleDataById[M]>,
): void {
  const guildId = state.selectedGuildId;
  if (!guildId) return;

  document.querySelectorAll<HTMLInputElement>("[data-config-toggle]").forEach((input) => {
    input.addEventListener("change", async () => {
      const key = input.dataset.configToggle;
      if (!key) return;
      try {
        await api.updateConfig(guildId, { [key]: input.checked });
        toast(input.checked ? "Ativado ✅" : "Desativado");
      } catch (error) {
        input.checked = !input.checked;
        handleApiError(error, "Não foi possível salvar.");
      }
    });
  });

  if (moduleId === "comunidade") {
    document.querySelectorAll<HTMLButtonElement>("[data-publish-panel]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api.publishReactionRolePanel(guildId, btn.dataset.publishPanel ?? "");
          toast("Painel publicado no Discord 🎉");
          await openModule("comunidade");
        } catch (error) {
          handleApiError(error, "Não foi possível publicar o painel.");
        }
      });
    });
    void (async () => {
      try {
        const [{ channels }, { roles }] = await Promise.all([
          api.channels(guildId),
          api.roles(guildId),
        ]);
        $<HTMLSelectElement>("#panelChannel").innerHTML = channels
          .map((c) => `<option value="${esc(c.id)}">#${esc(c.name)}</option>`).join("");
        $<HTMLSelectElement>("#panelRole").innerHTML = roles
          .filter((r) => !r.managed)
          .map((r) => `<option value="${esc(r.id)}">${esc(r.name)}</option>`).join("");
      } catch (error) {
        handleApiError(error, "Não foi possível listar canais/cargos.");
      }
    })();
    $("#createPanel").addEventListener("click", async () => {
      const title = $<HTMLInputElement>("#panelTitle").value.trim();
      const emoji = $<HTMLInputElement>("#panelEmoji").value.trim();
      const channelId = $<HTMLSelectElement>("#panelChannel").value;
      const roleId = $<HTMLSelectElement>("#panelRole").value;
      const mode = $<HTMLSelectElement>("#panelMode").value as ReactionRoleMode;
      if (!title || !emoji || !channelId || !roleId) {
        toast("Preencha título, canal, emoji e cargo.");
        return;
      }
      try {
        await api.createReactionRolePanel(guildId, {
          channel_id: channelId, title, mode,
          pairs: [{ emoji, role_id: roleId }],
        });
        toast("Painel criado ✅ Publique para aparecer no Discord.");
        await openModule("comunidade");
      } catch (error) {
        handleApiError(error, "Não foi possível criar o painel.");
      }
    });
  }

  if (moduleId === "engajamento") {
    const updatePreview = (): void => {
      $("#welcomePreviewTitle").textContent = $<HTMLInputElement>("#welcomeTitle").value;
      $("#welcomePreview").textContent = $<HTMLTextAreaElement>("#welcomeText").value
        .replaceAll("{usuario}", "@novo-membro")
        .replaceAll("{membro}", "@novo-membro");
    };
    $<HTMLInputElement>("#welcomeTitle").addEventListener("input", updatePreview);
    $<HTMLTextAreaElement>("#welcomeText").addEventListener("input", updatePreview);
    updatePreview();
    $("#saveWelcome").addEventListener("click", async () => {
      try {
        await api.updateConfig(guildId, {
          welcome_title: $<HTMLInputElement>("#welcomeTitle").value,
          welcome_description: $<HTMLTextAreaElement>("#welcomeText").value,
        });
        toast("Boas-vindas salvas ✅");
      } catch (error) {
        handleApiError(error, "Não foi possível salvar as boas-vindas.");
      }
    });
  }

  if (moduleId === "conta") {
    $("#logoutFromConta").addEventListener("click", () => void logout());
  }
  void envelope;
}

/* ---------------- Demonstração (sem back-end, sinalizada) ---------------- */

function demoSwitch(key: string, label: string, desc: string): string {
  const checked = state.demo.toggles[key] ?? true;
  return `<div class="row" style="background:#f6efff"><span>${esc(label)}<small>${esc(desc)}</small></span>
    <label class="switch"><input type="checkbox" data-demo-toggle="${esc(key)}" ${checked ? "checked" : ""}><span></span></label></div>`;
}

function demoView(moduleId: ModuleId): string {
  const note = `<p class="subtitle">🧪 Demonstração — dados de exemplo, sem acesso real ao Discord.</p>`;
  switch (moduleId) {
    case "visao-geral":
      return `<h2>Visão geral</h2>${note}<div class="panel-grid">
        <article class="card"><h3>👥 Membros ativos</h3><p class="metric">1.284</p><p>+12% esta semana</p></article>
        <article class="card"><h3>💬 Mensagens hoje</h3><p class="metric">3.412</p><p>+8% vs. ontem</p></article>
        <article class="card"><h3>🎟️ Tickets resolvidos</h3><p class="metric">27</p><p>Tempo médio de 4 min</p></article>
        <article class="card"><h3>🟢 Ativos agora</h3><p class="metric">89</p><p>Em canais de texto e voz</p></article></div>`;
    case "comunidade": {
      const roles = state.demo.roles;
      return `<h2>Comunidade · Cargos por reação</h2>${note}<div class="panel-grid">
        <article class="card"><h3>Cargos configurados (${roles.length})</h3>
          ${roles.map((r, i) => `<div class="row" style="background:${esc(r.color)}22"><span>${esc(r.emoji)} ${esc(r.name)}<small>Cor ${esc(r.color)}</small></span>
            <label class="switch"><input type="checkbox" data-demo-role="${i}" ${r.on ? "checked" : ""}><span></span></label></div>`).join("")}
          ${demoSwitch("unique", "Escolha exclusiva (unique)", "Apenas um cargo por vez; o anterior é removido.")}
          <button class="btn btn-pink" data-demo-toast="Alterações salvas (demonstração) ✅">Salvar alterações</button>
          <button class="btn btn-discord" data-demo-toast="Painel publicado (demonstração) 🎉">Publicar no Discord</button>
        </article>
        <article class="card"><h3>Prévia ao vivo — mensagem no Discord</h3>
          <div class="embed"><span class="tag">Sophia · BOT</span><h3>✨ Escolha seu cargo!</h3>
          <p>Reaja para receber um cargo. Você pode escolher apenas 1 cargo por vez.</p>
          <div class="role-btns">${roles.filter((r) => r.on).map((r) => `<button style="background:${esc(r.color)}">${esc(r.emoji)} ${esc(r.name)}</button>`).join("")}</div></div>
        </article></div>`;
    }
    case "moderacao":
      return `<h2>Moderação</h2>${note}<div class="panel-grid">
        <article class="card"><h3>Filtros</h3>
          ${demoSwitch("antispam", "Filtro antispam", "Detecta flood e mensagens repetidas.")}
          ${demoSwitch("links", "Bloquear links suspeitos", "Remove links fora da lista permitida.")}
          ${demoSwitch("words", "Palavras bloqueadas", "12 termos configurados.")}
        </article>
        <article class="card"><h3>Ações recentes</h3>
          <div class="row" style="background:#ffe3f4"><span>⚠️ @tech_user — spam detectado<small>hoje, 14:32 · AutoMod</small></span></div>
          <div class="row" style="background:#e3fff6"><span>✅ Mensagem removida — link suspeito<small>hoje, 13:05 · Sophia</small></span></div>
        </article></div>`;
    case "seguranca":
      return `<h2>Segurança</h2>${note}<article class="card">
        <table><tr><th>Perfil</th><th>Menus visíveis</th><th>Pode publicar</th><th>Status</th></tr>
        <tr><td>Administrador</td><td>Todos</td><td>Sim</td><td>Ativo</td></tr>
        <tr><td>Moderador</td><td>Visão geral, Comunidade, Moderação, Suporte, Registros</td><td>Não</td><td>Ativo</td></tr>
        <tr><td>Membro</td><td>Visão geral, Conta</td><td>Não</td><td>Ativo</td></tr></table>
        ${demoSwitch("mfa", "Exigir verificação em duas etapas", "Para perfis com permissão de publicação.")}
        </article>`;
    case "suporte": {
      const tickets = state.demo.tickets;
      return `<h2>Suporte</h2>${note}<div class="panel-grid">
        <article class="card"><h3>Tickets (${tickets.length})</h3>
          ${tickets.map((t) => `<div class="row" style="background:#f6efff"><span>🎟️ ${esc(t.title)}<small>${esc(t.status)}</small></span></div>`).join("")}
        </article>
        <article class="card"><h3>Abrir ticket de teste</h3>
          <label>Assunto</label><input type="text" id="ticketTitle" placeholder="Descreva o problema">
          <button class="btn btn-pink" id="addTicket">Abrir ticket</button>
        </article></div>`;
    }
    case "conteudo":
      return `<h2>Conteúdo</h2>${note}<div class="panel-grid">
        <article class="card"><h3>Nova mensagem programada</h3>
          <label>Título</label><input type="text" id="postTitle" placeholder="Ex.: Live hoje às 20h!">
          <label>Texto</label><textarea id="postBody" rows="4" placeholder="Escreva o anúncio…"></textarea>
          <button class="btn btn-pink" data-demo-toast="Mensagem programada (demonstração) ✅">Programar envio</button>
        </article>
        <article class="card"><h3>Prévia</h3><div class="embed"><span class="tag">Sophia · BOT</span>
          <h3 id="postPreviewTitle">Seu título aqui</h3><p id="postPreviewBody">O texto do anúncio aparece nesta prévia.</p></div>
        </article></div>`;
    case "engajamento":
      return `<h2>Engajamento</h2>${note}<div class="panel-grid">
        <article class="card"><h3>Mensagem de boas-vindas</h3>
          <label>Texto</label><textarea id="welcomeText" rows="3">${esc(state.demo.welcome)}</textarea>
          <button class="btn btn-pink" id="saveWelcome">Salvar alterações</button>
          ${demoSwitch("levels", "Sistema de níveis", "XP por mensagem e cargos por nível.")}
        </article>
        <article class="card"><h3>Prévia ao vivo</h3><div class="embed"><span class="tag">Sophia · BOT</span>
          <p id="welcomePreview"></p></div></article></div>`;
    case "voz":
      return `<h2>Voz</h2>${note}<div class="panel-grid">
        <article class="card"><h3>🎙️ Sala principal</h3><p class="metric">23</p><p>membros conectados agora</p></article>
        <article class="card"><h3>🎮 Sala de jogos</h3><p class="metric">11</p><p>membros conectados agora</p></article>
        <article class="card"><h3>⏱️ Tempo em voz (semana)</h3><p class="metric">412h</p><p>+18% vs. semana anterior</p></article></div>`;
    case "registros":
      return `<h2>Registros</h2>${note}<article class="card">
        <table><tr><th>Quando</th><th>Quem</th><th>Ação</th></tr>
        <tr><td>hoje, 14:32</td><td>AutoMod</td><td>Removeu mensagem com spam</td></tr>
        <tr><td>hoje, 13:05</td><td>Sophia</td><td>Publicou painel de cargos em #pegar-cargos</td></tr>
        <tr><td>hoje, 11:48</td><td>Rebeca</td><td>Atualizou a mensagem de boas-vindas</td></tr></table></article>`;
    case "conta":
      return `<h2>Conta</h2>${note}<article class="card"><h3>👋 Rebeca</h3>
        <p>Servidor principal: <strong>${esc(selectedGuildName())}</strong></p>
        ${demoSwitch("notifications", "Notificações do painel", "Avisos de tickets e ações de moderação.")}
        </article>`;
    case "plano":
      return `<h2>Plano</h2>${note}<div class="panel-grid">
        <article class="card featured"><h3>Premium mensal</h3><p class="price">R$ 29,90<span>/mês</span></p><p>Todos os módulos liberados.</p></article>
        <article class="card"><h3>Premium anual</h3><p class="price">12× R$ 25,90</p><p>Mesmo Premium, com desconto no plano anual.</p></article></div>`;
  }
}

function bindDemo(moduleId: ModuleId): void {
  document.querySelectorAll<HTMLInputElement>("[data-demo-toggle]").forEach((input) => {
    input.addEventListener("change", () => {
      const key = input.dataset.demoToggle;
      if (key) state.demo.toggles[key] = input.checked;
      toast(input.checked ? "Ativado ✅" : "Desativado");
    });
  });
  document.querySelectorAll<HTMLButtonElement>("[data-demo-toast]").forEach((btn) => {
    btn.addEventListener("click", () => toast(btn.dataset.demoToast ?? ""));
  });
  if (moduleId === "comunidade") {
    document.querySelectorAll<HTMLInputElement>("[data-demo-role]").forEach((input) => {
      input.addEventListener("change", () => {
        const role = state.demo.roles[Number(input.dataset.demoRole)];
        if (role) role.on = input.checked;
        void openModule("comunidade");
      });
    });
  }
  if (moduleId === "engajamento") {
    const update = (): void => {
      $("#welcomePreview").textContent = $<HTMLTextAreaElement>("#welcomeText").value
        .replaceAll("{membro}", "@novo-membro");
    };
    $<HTMLTextAreaElement>("#welcomeText").addEventListener("input", update);
    update();
    $("#saveWelcome").addEventListener("click", () => {
      state.demo.welcome = $<HTMLTextAreaElement>("#welcomeText").value;
      toast("Boas-vindas salvas (demonstração) ✅");
    });
  }
  if (moduleId === "suporte") {
    $("#addTicket").addEventListener("click", () => {
      const title = $<HTMLInputElement>("#ticketTitle").value.trim();
      if (!title) { toast("Escreva o assunto do ticket."); return; }
      state.demo.tickets.unshift({ title, status: "Aberto" });
      void openModule("suporte");
      toast("Ticket aberto 🎟️");
    });
  }
  if (moduleId === "conteudo") {
    $<HTMLInputElement>("#postTitle").addEventListener("input", (e) => {
      $("#postPreviewTitle").textContent = (e.target as HTMLInputElement).value || "Seu título aqui";
    });
    $<HTMLTextAreaElement>("#postBody").addEventListener("input", (e) => {
      $("#postPreviewBody").textContent = (e.target as HTMLTextAreaElement).value || "O texto do anúncio aparece nesta prévia.";
    });
  }
}

/* ---------------- Tema, idioma, sair ---------------- */

function applyTheme(theme: ThemePreference): void {
  const dark = theme === "dark"
    || (theme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.body.classList.toggle("dark", dark);
  $("#themeBtn").textContent = dark ? "☀️" : "🌙";
}

const I18N: Record<LocalePreference, Record<string, string>> = {
  "pt-BR": { login: "Entrar com Discord", invite: "Convidar a Sophia", learn: "Saiba mais", clientView: "Painel de controle" },
  "en-US": { login: "Log in with Discord", invite: "Invite Sophia", learn: "Learn more", clientView: "Control panel" },
  "es-ES": { login: "Entrar con Discord", invite: "Invitar a Sophia", learn: "Saber más", clientView: "Panel de control" },
};

function applyLocale(locale: LocalePreference): void {
  const dict = I18N[locale];
  document.querySelectorAll<HTMLElement>("[data-i18n]").forEach((el) => {
    const key = el.dataset.i18n;
    if (key && dict[key]) el.textContent = dict[key];
  });
  $<HTMLSelectElement>("#langSelect").value = locale;
  document.documentElement.lang = locale;
}

async function savePreferences(update: { theme?: ThemePreference; locale?: LocalePreference }): Promise<void> {
  if (state.mode !== "auth") return;
  try {
    await api.saveState(update);
  } catch (error) {
    handleApiError(error, "Não foi possível salvar a preferência.");
  }
}

async function logout(): Promise<void> {
  if (state.mode === "auth") {
    try {
      await api.logout();
    } catch (error) {
      handleApiError(error, "Não foi possível sair.");
      return;
    }
    state.mode = "public";
    state.bootstrap = null;
    state.guilds = [];
    state.selectedGuildId = null;
  } else if (state.mode === "demo") {
    state.demo.loggedIn = false;
  }
  showHome();
  toast("Você saiu do painel.");
}

/* ---------------- Ligação dos controles e início ---------------- */

function bindChrome(): void {
  $<HTMLInputElement>("#commandSearch").addEventListener("input", (e) => {
    renderCommands((e.target as HTMLInputElement).value);
  });
  document.querySelectorAll<HTMLElement>("[data-nav]").forEach((btn) => {
    btn.addEventListener("click", () => {
      showHome();
      const target = btn.dataset.nav ?? "home";
      document.querySelectorAll<HTMLElement>(".topmenu button").forEach((x) =>
        x.classList.toggle("active", x.dataset.nav === target));
      if (target !== "home") document.getElementById(target)?.scrollIntoView({ behavior: "smooth" });
      else window.scrollTo({ top: 0, behavior: "smooth" });
    });
  });
  $("#loginBtn").addEventListener("click", login);
  $("#panelBtn").addEventListener("click", openControlPanel);
  $("#userChip").addEventListener("click", openControlPanel);
  $("#logoutBtn").addEventListener("click", () => void logout());
  $("#addBtn").addEventListener("click", invite);
  $("#learnBtn").addEventListener("click", () =>
    document.getElementById("features")?.scrollIntoView({ behavior: "smooth" }));
  $("#closeServerModal").addEventListener("click", () => { $("#serverModal").hidden = true; });
  $("#serverList").addEventListener("click", (e) => {
    const target = e.target as HTMLElement;
    const enter = target.closest<HTMLElement>("[data-enter-guild]");
    const inviteBtn = target.closest<HTMLElement>("[data-invite-guild]");
    const fav = target.closest<HTMLElement>("[data-favorite-guild]");
    if (enter?.dataset.enterGuild) void enterGuild(enter.dataset.enterGuild);
    else if (inviteBtn) invite();
    else if (fav?.dataset.favoriteGuild) {
      const id = fav.dataset.favoriteGuild;
      if (favoriteGuilds.has(id)) favoriteGuilds.delete(id); else favoriteGuilds.add(id);
      chooseServer();
    }
  });
  $("#sideMenu").addEventListener("click", (e) => {
    const btn = (e.target as HTMLElement).closest<HTMLElement>("[data-module]");
    const extra = (e.target as HTMLElement).closest<HTMLElement>("[data-extra]");
    if (btn?.dataset.module) void openModule(btn.dataset.module as ModuleId);
    else if (extra?.dataset.extra) openExtra(extra.dataset.extra, extra.textContent?.trim().replace(/^\S+\s/, "") ?? extra.dataset.extra);
  });
  $<HTMLSelectElement>("#guildSelect").addEventListener("change", (e) => {
    void enterGuild((e.target as HTMLSelectElement).value);
  });
  $("#breadcrumb").addEventListener("click", (e) => {
    const btn = (e.target as HTMLElement).closest<HTMLElement>("[data-breadcrumb]");
    if (!btn) return;
    if (btn.dataset.breadcrumb === "inicio") showHome();
    else if (btn.dataset.breadcrumb === "painel-de-controle") chooseServer();
    else if (btn.dataset.breadcrumb === "servidor" && state.selectedGuildId) {
      void openModule("visao-geral");
    }
  });
  $("#themeBtn").addEventListener("click", () => {
    const theme: ThemePreference = document.body.classList.contains("dark") ? "light" : "dark";
    applyTheme(theme);
    void savePreferences({ theme });
  });
  $<HTMLSelectElement>("#langSelect").addEventListener("change", (e) => {
    const locale = (e.target as HTMLSelectElement).value as LocalePreference;
    applyLocale(locale);
    void savePreferences({ locale });
  });
}

async function init(): Promise<void> {
  renderHome();
  renderSideMenu();
  bindChrome();
  applyTheme("system");
  try {
    const bootstrap = await api.bootstrap();
    state.mode = "auth";
    state.bootstrap = bootstrap;
    state.guilds = bootstrap.guilds;
    state.readOnly = false;
    applyTheme(bootstrap.preferences.theme);
    applyLocale(bootstrap.preferences.locale);
    const savedModule = bootstrap.state.current_module_id;
    if (savedModule && MODULES.some((m) => m.id === savedModule)) {
      state.currentModule = savedModule as ModuleId;
    }
    showHome();
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      // Back-end presente, sem sessão: página pública + login (não é demo).
      state.mode = "public";
      state.readOnly = true;
      showHome();
      return;
    }
    if (error instanceof ApiError && error.status !== 404) {
      state.mode = "public";
      state.readOnly = true;
      showHome();
      toast("A Sophia está indisponível no momento. Tente de novo em instantes.");
      return;
    }
    // Sem back-end alcançável (protótipo estático): demonstração sinalizada.
    state.mode = "demo";
    state.guilds = DEMO_GUILDS;
    showHome();
  }
}

void init();
