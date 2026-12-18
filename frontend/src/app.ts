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
 * Sem back-end alcançável, página pública somente leitura; demonstração
 * só com ?demo=1 explícito, dados de exemplo só em memória — nada de
 * sessão/estado/formulário em armazenamento local do navegador.
 */

import {
  ApiError,
  LOGIN_PATH,
  SophiaApi,
  type BreadcrumbItem,
  type ComunidadeData,
  type ContaData,
  type EngajamentoData, type GuildCommands,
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
import {
  DAILY_REWARD, NOTIFICATION_OPTIONS, OAUTH_SCOPE_LABELS, SHOP_ITEMS,
  authErrorMessage, buyItem, claimDaily, guildAccess, inviteUrl, loginAction, nextOnboardingStep,
  normalizeFavoriteGuildIds, onboardingCanFinish, parseUiPreferencesCookie, shipScore,
  COMMAND_CATEGORIES, MODERATION_PANELS, PAYMENT_METHODS, PERMISSION_MATRIX,
  commandSynonymsWithPrefix, commandToggleAccess, commandToggleKey,
  groupCommandsByCategory, simulateCommandTest, simulateReactionRole,
  validateReactionRoleDraft, type CatalogCommand, type CommandTestResult,
  type ReactionRoleDraft, type ReactionRoleDraftPair,
  PLAN_LIMITS, PREMIUM_COMPARISON, PREMIUM_PLANS, auditCsv, auditModuleOf,
  filterAudit, filterCommands, formatBrl, withinPlanLimit, type AuditRow,
  guildInitials, planAnnualTotal, planMonthlyPrice, pollPercent, sortFavoritesFirst,
  validReminder, voteSuggestion,
  toggleFavoriteGuildId, uiPreferencesCookie, userIdentity, type BillingCycle, type UiPreferences, type UserIdentity,
  EMBED_COLORS, EMBED_COMMAND, JOIN_LEAVE_PENDING_REASON, MESSAGE_PLACEHOLDERS, MESSAGE_TEMPLATES,
  cloneJoinLeaveMessage, defaultJoinLeaveConfig, emptyEmbed, formatMessageJson,
  joinLeaveAccess, messageFromJson, messageTemplateById, messageToJson,
  renderPlaceholders, validDeleteAfterSeconds, validateJoinLeaveMessage,
  welcomeEmbedExample,
  type JoinLeaveConfig, type JoinLeaveKind, type JoinLeaveMessage,
  type MessageEditorView, type MessageLayout, type PlaceholderContext,
  visibleModuleIds, visibleServerNav, visibleSubfunctions, type OnboardingStep,
} from "./panels.js";
import { translate } from "./i18n.js";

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

let currentLocale: LocalePreference = "pt-BR";
let currentDark = true; // padrão: tema escuro do protótipo aprovado
let cookiePreferences: UiPreferences | null = null;

function persistUiPreferences(): void {
  cookiePreferences = {
    theme: currentDark ? "dark" : "light",
    locale: currentLocale,
  };
  document.cookie = uiPreferencesCookie(
    cookiePreferences,
    window.location.protocol === "https:",
  );
}
const SUN_ICON = `<svg class="theme-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>`;
const MOON_ICON = `<svg class="theme-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>`;
function t(text: string, vars: Record<string, string | number> = {}): string {
  return translate(currentLocale, text, vars);
}

/** Acessibilidade das telas renderizadas: rótulos, escopo de tabela e foco. */
function enhanceAccessibility(root: ParentNode = document): void {
  root.querySelectorAll("th").forEach((th) => th.setAttribute("scope", "col"));
  root.querySelectorAll<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>(
    "input, select, textarea",
  ).forEach((field) => {
    if (field.getAttribute("aria-label") || field.id && document.querySelector(`label[for="${field.id}"]`)) return;
    const wrap = field.closest("label");
    const prev = field.previousElementSibling;
    const label = wrap?.textContent?.trim()
      || (prev?.tagName === "LABEL" ? prev.textContent?.trim() : "")
      || field.getAttribute("placeholder") || "";
    if (label) field.setAttribute("aria-label", label.replace(/\s+/g, " "));
  });
  root.querySelectorAll<HTMLElement>(".workspace h2, .modal-card h2").forEach((h) => {
    h.tabIndex = -1;
  });
}

let lastFocused: HTMLElement | null = null;
function openModal(selector: string): void {
  const modal = $(selector);
  lastFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  modal.hidden = false;
  enhanceAccessibility(modal);
  const focusable = modal.querySelector<HTMLElement>(
    "button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex='-1']",
  );
  focusable?.focus();
}
function closeModal(selector: string): void {
  $(selector).hidden = true;
  lastFocused?.focus();
  lastFocused = null;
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
interface DemoReactionPanel {
  id: string; title: string; description: string; channel: string;
  mode: ReactionRoleMode; pairs: ReactionRoleDraftPair[]; published: boolean;
}
interface DemoState {
  loggedIn: boolean;
  roles: DemoRole[];
  tickets: Array<{ title: string; status: string }>;
  welcome: string;
  joinLeaveByGuild: Record<string, JoinLeaveConfig>;
  toggles: Record<string, boolean>;
  stars: number;
  dailyClaimed: boolean;
  ownedItems: string[];
  notifications: Set<string>;
  connectedAccounts: Record<string, boolean>;
  profile: { layout: string; background: string; preset: string; mascot: string };
  shipOverrides: Record<string, number>;
  reputations: Array<{ user: string; points: number }>;
  apiKeys: Array<{ name: string; masked: string }>;
  onboardingDone: boolean;
  prefix: string;
  commandChannels: Set<string>;
  customCommands: Array<{ name: string; reply: string }>;
  memberCounter: { channel: string; template: string };
  lootClaimed: boolean;
  sessions: Array<{ id: string; device_label: string; current: boolean; last_seen_at: number }>;
  disabledCommands: Set<string>;
  commandQuery: string;
  commandCategory: string;
  commandTestInput: string;
  commandTestResult: CommandTestResult | null;
  reactionPanels: DemoReactionPanel[];
  reactionSimulated: Record<string, string[]>;
  reactionEditingId: string | null;
  reactionDraft: ReactionRoleDraft | null;
  auditQuery: string;
  auditModule: string;
  reasons: string[];
  punishments: Array<{ member: string; type: string; reason: string; when: string }>;
  levelRoles: Array<{ level: number; role: string }>;
  levelMessage: string;
  xpResetDone: boolean;
  socialAlerts: Array<{ platform: string; account: string; channel: string; message: string; on: boolean }>;
  dreams: number;
  trinkets: Array<{ name: string; price: number; owned: boolean }>;
  suggestions: Array<{ title: string; author: string; votes: number; voted: boolean; status: string }>;
  polls: Array<{ question: string; options: Array<{ label: string; votes: number }>; voted: number | null; ends: string }>;
  reminders: Array<{ title: string; when: string; channel: string; kind: string }>;
}

const state = {
  mode: "loading" as Mode,
  bootstrap: null as FrontendBootstrap | null,
  guilds: [] as PanelGuild[],
  selectedGuildId: null as string | null,
  currentModule: "visao-geral" as ModuleId,
  currentSubId: null as string | null,
  currentExtraId: null as string | null,
  favoriteGuildIds: [] as string[],
  readOnly: false,
  guildCommands: null as GuildCommands | null,
  guildCommandsGuildId: null as string | null,
  guildCommandsError: null as string | null,
  mentionChannels: [] as Array<{ id: string; name: string }>,
  mentionChannelsGuildId: null as string | null,
  authConfig: null as { configured?: boolean; login_url?: string; scopes?: string[]; invite_url?: string | null } | null,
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
    joinLeaveByGuild: {},
    toggles: {},
    stars: 850,
    dailyClaimed: false,
    ownedItems: ["ins-estrela"],
    notifications: new Set(["novidades", "status"]),
    connectedAccounts: { twitch: false, youtube: false },
    profile: { layout: "Clássico", background: "Padrão Sophia", preset: "Nenhuma", mascot: "Corujinha" },
    shipOverrides: {},
    reputations: [
      { user: "@membro-exemplo", points: 42 },
      { user: "@ajudante", points: 37 },
    ],
    apiKeys: [],
    onboardingDone: false,
    prefix: "s!",
    commandChannels: new Set(["#comandos", "#geral"]),
    customCommands: [{ name: "regras", reply: "Leia as regras em #regras 📜" }],
    memberCounter: { channel: "#contador", template: "👥 Somos {total} membros!" },
    lootClaimed: false,
    disabledCommands: new Set(),
    commandQuery: "",
    commandCategory: "Todas",
    commandTestInput: "",
    commandTestResult: null,
    reactionPanels: [{
      id: "demo-painel-cargos", title: "✨ Escolha seu cargo!",
      description: "Reaja para receber um cargo. Você pode escolher apenas 1 cargo por vez.",
      channel: "#pegar-cargos", mode: "unique", published: false,
      pairs: [
        { emoji: "🎮", roleId: "Jogador", label: "Jogador" },
        { emoji: "🎨", roleId: "Criativo", label: "Criativo" },
        { emoji: "💻", roleId: "Dev", label: "Dev" },
      ],
    }],
    reactionSimulated: {},
    reactionEditingId: null,
    reactionDraft: null,
    auditQuery: "",
    auditModule: "todos",
    reasons: ["Spam", "Link suspeito", "Linguagem ofensiva", "Flood"],
    punishments: [
      { member: "@tech_user", type: "Aviso", reason: "Spam", when: "hoje, 14:32" },
      { member: "@link_spam", type: "Silêncio 10min", reason: "Link suspeito", when: "hoje, 13:05" },
    ],
    levelRoles: [
      { level: 5, role: "🌱 Iniciante" }, { level: 10, role: "⭐ Veterano" },
      { level: 25, role: "👑 Lenda" },
    ],
    levelMessage: "🎉 {usuario} subiu para o nível {nivel}!",
    xpResetDone: false,
    dreams: 1250,
    trinkets: [
      { name: "🧸 Corujinha de pelúcia", price: 300, owned: false },
      { name: "🎩 Chapéu de festa", price: 150, owned: true },
      { name: "🔮 Bola de cristal", price: 800, owned: false },
      { name: "🪄 Varinha de estrelas", price: 500, owned: false },
    ],
    socialAlerts: [
      { platform: "YouTube", account: "@MABGEEK", channel: "#anuncios", message: "📺 Vídeo novo de {conta}: {titulo} {link}", on: true },
      { platform: "Twitch", account: "mabgeek", channel: "#anuncios", message: "🔴 {conta} está ao vivo: {titulo} {link}", on: true },
    ],
    suggestions: [
      { title: "Canal de arte toda sexta", author: "@criativa", votes: 24, voted: false, status: "Em análise" },
      { title: "Noite de jogos no sábado", author: "@jogador", votes: 41, voted: true, status: "Aprovada" },
    ],
    polls: [{ question: "Qual evento fazemos sábado?", ends: "amanhã, 20h", voted: null,
      options: [{ label: "🎮 Jogos", votes: 18 }, { label: "🎬 Filme", votes: 11 }, { label: "🎨 Arte", votes: 7 }] }],
    reminders: [
      { title: "Live da MAB GEEK", when: "2026-12-20 20:00", channel: "#anuncios", kind: "Lembrete" },
      { title: "Aniversário da comunidade", when: "2027-01-15 09:00", channel: "#geral", kind: "Aniversário" },
    ],
    sessions: [
      { id: "demo-atual", device_label: "Chrome · Windows", current: true, last_seen_at: Date.now() / 1000 },
      { id: "demo-celular", device_label: "Safari · iPhone", current: false, last_seen_at: Date.now() / 1000 - 86400 },
    ],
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

const COMMANDS: Array<[string,string,string,string,string?]> = [
 ["/sophia info","Mostra informações sobre a Sophia, a assistente geek da MAB Geek ★","Discord","!sophia info, !botinfo","Disponível na Sophia de Bolso"],
 ["/sophia convidar","Envia o link de convite para me adicionar em outros servidores!","Discord","!sophia convidar, !invite, !convidar, !convidarbot, !invitebot, !convite","Disponível na Sophia de Bolso"],
 ["/limpar","Escolha um número de 1 a 1.000 mensagens para serem limpas, de pessoas específicas ou não.","Moderação","!limpar, !clean, !clear","Permissão: Gerenciar mensagens"],
 ["/ban","Bane usuários do seu servidor.","Moderação","!ban, !banir, !hackban, !forceban","Permissão: Banir membros"],
 ["/ship","O amor está no ar! Verifique se o seu casal dos sonhos irá funcionar... ou não!","Diversão","!ship, !shippar","Disponível na Sophia de Bolso"],
 ["/enquete","Cria uma enquete rápida com reações para votar.","Diversão","!enquete, !poll"],
 ["/sorteio","Inicia um sorteio com tempo e número de ganhadores.","Diversão","!sorteio, !giveaway"],
 ["/perfil","Cartão de perfil com cargos, nível e conquistas.","Social","!perfil, !profile","Disponível na Sophia de Bolso"],
 ["/nivel","Exibe seu nível, XP e posição no ranking do servidor.","Social","!nivel, !level, !rank","Disponível na Sophia de Bolso"],
 ["/ranking","Top membros mais ativos da semana.","Social","!ranking, !top"],
 ["/cargo","Pega ou remove um cargo de interesse (games, animes, HQs...).","Social","!cargo, !role"],
 ["/noticia","Mostra a notícia mais recente do Jornal MAB Geek.","Miscelânea","!noticia, !jornal"],
 ["/evento","Agenda e divulga eventos da comunidade.","Miscelânea","!evento, !eventos"],
 ["/ajuda","Lista todos os comandos disponíveis no servidor.","Utilitários","!ajuda, !help","Disponível na Sophia de Bolso"],
 ["/lembrete","A Sophia te lembra de algo no horário escolhido.","Utilitários","!lembrete, !remind","Disponível na Sophia de Bolso"],
];

function renderHome(): void {
renderCommands("");
}

function renderCommands(query: string): void {
  const list = COMMANDS.filter(([cmd, desc, cat, syn]) =>
    `${cmd} ${desc} ${t(desc)} ${cat} ${t(cat)} ${syn}`.toLowerCase().includes(query.toLowerCase()),
  );
  $("#commandCards").innerHTML = list.length
    ? list.map(([cmd, desc, cat, syn, pill]) => `<button type="button" class="cmd-card" data-home-command="${esc(cmd)}" aria-label="${esc(cmd)}"><code>${esc(cmd)}</code><p>${esc(t(desc))}</p><span class="cmd-cat">${esc(t("Categoria"))}: ${esc(t(cat))}</span><p class="cmd-home-syn"><b>${esc(t("Sinônimos"))}:</b> ${esc(syn)}</p>${pill ? `<span class="cmd-home-seal">${esc(t(pill))}</span>` : ""}</button>`).join("")
    : `<p class="cmd-empty">${t("Nenhum comando encontrado com esse termo.")}</p>`;
}

function showHome(): void {
  $("#homeView").hidden = false;
  $("#panelView").hidden = true;
  $("#serverModal").hidden = true;
  refreshAuthChrome();
}


/** Usuário da sessão: bootstrap (auth) ou identidade demo consistente. */
function currentIdentity(): UserIdentity {
  return userIdentity(state.bootstrap?.user, state.mode !== "auth");
}
function avatarHtml(identity: UserIdentity, className = "chip-avatar"): string {
  return identity.avatarUrl
    ? `<img class="${className}" src="${esc(identity.avatarUrl)}" alt="" referrerpolicy="no-referrer">`
    : `<span class="${className} avatar-initials" aria-hidden="true">${esc(identity.initials)}</span>`;
}
function identityLabel(identity: UserIdentity): string {
  return identity.demo
    ? `${t(identity.displayName)} (${t("demonstração")})`
    : identity.displayName;
}

function refreshAuthChrome(): void {
  const loggedIn = state.mode === "auth" || (state.mode === "demo" && state.demo.loggedIn);
  const chip = $("#userChip");
  chip.hidden = !loggedIn;
  $("#logoutBtn").hidden = !loggedIn;
  $("#loginBtn").hidden = loggedIn;
  if (loggedIn) {
    const identity = currentIdentity();
    const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
    const profile = guild ? ` · ${t(guildAccess(guild).profile)}` : "";
    chip.innerHTML = `${avatarHtml(identity)} <span class="chip-name">${esc(identityLabel(identity))}${esc(profile)}</span>`;
    chip.setAttribute("aria-label", `${t("Sessão do portal")}: ${identity.displayName} (${identity.handle})${profile}`);
    chip.title = `${identity.displayName} (${identity.handle})`;
  } else {
    chip.innerHTML = "";
    chip.removeAttribute("title");
  }
  $("#demoBanner").hidden = state.mode !== "demo";
}

/* ---------------- Login, convite e escolha do servidor ---------------- */

function login(): void {
  const action = loginAction(state.mode, state.bootstrap?.auth ?? state.authConfig);
  if (action.kind === "wait") {
    if (state.mode === "auth") chooseServer();
    else toast(t("Carregando a Sophia… tente de novo em instantes."));
    return;
  }
  if (action.kind === "demo-authorize") {
    openAuthModal(action.scopes);
    return;
  }
  if (action.kind === "unavailable") {
    openLoginUnavailableModal(action.scopes);
    return;
  }
  // Back-end presente: navega para a rota same-origin; o Discord mostra a
  // tela oficial de autorização (app, conta conectada, escopos, destino,
  // política/termos, Cancelar/Autorizar) e o callback abre a sessão.
  window.location.href = action.url || LOGIN_PATH;
}

/**
 * OAuth ainda não configurado neste ambiente: mensagem amigável, sem
 * redirecionar ao Discord (evita "Formato de formulário inválido" com
 * client_id placeholder). Oferece a demonstração sinalizada.
 */
function openLoginUnavailableModal(scopes: readonly string[]): void {
  $("#authBody").innerHTML = `
    <h2 id="authTitle">🦉 ${t("Entrar com Discord em configuração")}</h2>
    <article class="card">
      <p>${t("O login com o Discord ainda está sendo configurado neste ambiente, então não vamos te redirecionar agora.")}</p>
      <p><small>${t("Tente novamente em instantes; nenhum dado seu foi acessado.")}</small></p>
    </article>
    <div class="onboarding-actions">
      <button class="btn btn-ghost" id="authUnavailableClose">${t("Fechar")}</button>
    </div>`;
  openModal("#authModal");
  $("#authUnavailableClose").addEventListener("click", () => closeModal("#authModal"));
}

/**
 * Autorização simulada do protótipo estático (demo sinalizado), no mesmo
 * espírito da tela oficial do Discord: quem pede, conta conectada,
 * escopos do contrato (identify guilds — nunca email/bot), destino do
 * redirecionamento, política/termos e Cancelar/Autorizar. Nenhuma senha
 * é pedida e nenhum dado real é acessado.
 */
function openAuthModal(scopes: readonly string[]): void {
  const labels = scopes
    .map((scope) => OAUTH_SCOPE_LABELS[scope as keyof typeof OAUTH_SCOPE_LABELS])
    .filter(Boolean);
  $("#authBody").innerHTML = `
    <p class="auth-brand">💬 Discord <span class="badge-soon">${t("demonstração")}</span></p>
    <h2 id="authTitle">🦉 ${t("Sophia quer acessar sua conta Discord")}</h2>
    <p class="subtitle">${t("Conectado como")} <strong>${esc(currentIdentity().username)}</strong> <span class="badge-soon">${t("demonstração")}</span> · ${t("Não é você?")}</p>
    <article class="card"><h3>${t("Isso permitirá à Sophia:")}</h3>
      <ul>${labels.map((label) => `<li>✅ ${esc(t(label))}</li>`).join("")}
      <li>🚫 ${t("Não lê suas mensagens nem envia mensagens em seu nome")}</li></ul>
      <p><small>${t("Depois de autorizar, você volta ao Painel de controle da Sophia para escolher o servidor. Entrar com Discord é só autenticação: não convida nem instala a Sophia.")}</small></p>
      <p><small>${t("A política de privacidade e os termos da Sophia se aplicam a este aplicativo.")}</small></p>
    </article>
    <div class="onboarding-actions">
      <button class="btn btn-ghost" id="authCancel">${t("Cancelar")}</button>
      <button class="btn btn-discord" id="authAuthorize">${t("Autorizar e escolher servidor →")}</button>
    </div>`;
  openModal("#authModal");
  $("#authCancel").addEventListener("click", () => closeModal("#authModal"));
  $("#authAuthorize").addEventListener("click", () => {
    state.demo.loggedIn = true;
    $("#authModal").hidden = true;
    refreshAuthChrome();
    chooseServer();
    toast(t("Sessão de demonstração aberta — sem acesso real ao Discord."));
  });
}

/** Sessão do portal: usuário, perfil e permissões por servidor. */
function openSessionModal(): void {
  const user = state.bootstrap?.user;
  const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
  const access = guild ? guildAccess(guild) : null;
  const scopes = state.bootstrap?.auth.scopes ?? ["identify", "guilds"];
  $("#authBody").innerHTML = state.mode === "auth" && user ? `
    <h2 id="authTitle">👤 ${t("Sessão do portal")}</h2>
    <article class="card">
      <p class="identity-row">${avatarHtml(currentIdentity(), "identity-avatar")}<span><strong>${esc(user.display_name)}</strong><br><small>@${esc(user.username)}</small></span></p>
      <p>${t("Escopos autorizados")}: ${esc(scopes.join(" "))}</p>
      <p>${t("Sessão válida até")}: ${esc(new Date(state.bootstrap?.session.expires_at ?? "").toLocaleString(currentLocale))}</p>
      ${guild && access ? `<p>${t("Servidor")}: <strong>${esc(guild.name)}</strong><br>
        ${t("Perfil")}: <strong>${esc(t(access.profile))}</strong><br>
        ${t("Permissões")}: ${esc(access.permissions.map((p) => t(p)).join(", "))}</p>`
        : `<p>${t("Escolha um servidor para ver seu perfil e permissões nele.")}</p>`}
      <p><small>${t("Menu, funcionalidades e subfuncionalidades seguem este perfil por servidor; escrita exige gestão, CSRF e módulo implementado.")}</small></p>
    </article>
    <div class="onboarding-actions"><span></span>
      <button class="btn btn-pink" id="authClose">${t("Fechar")}</button></div>`
    : `
    <h2 id="authTitle">👤 ${t("Sessão do portal (demonstração)")}</h2>
    <article class="card"><p class="identity-row">${avatarHtml(currentIdentity(), "identity-avatar")}<span><strong>${esc(t(currentIdentity().displayName))}</strong> <span class="badge-soon">${t("demonstração")}</span><br><small>${esc(currentIdentity().handle)}</small></span></p>
      ${guild && access ? `<p>${t("Servidor")}: <strong>${esc(guild.name)}</strong><br>
        ${t("Perfil")}: <strong>${esc(t(access.profile))}</strong><br>
        ${t("Permissões")}: ${esc(access.permissions.map((p) => t(p)).join(", "))}</p>` : ""}
      <p><small>${t("Demonstração — nenhum dado real.")}</small></p></article>
    <div class="onboarding-actions"><span></span>
      <button class="btn btn-pink" id="authClose">${t("Fechar")}</button></div>`;
  openModal("#authModal");
  $("#authClose").addEventListener("click", () => closeModal("#authModal"));
}

/**
 * Limpa toda a sessão em memória (usuário/perfil/permissões/CSRF/estado):
 * depois de Sair, a jornada recomeça — Entrar com Discord → autorização
 * → sessão → escolha de servidores → janela do cliente.
 */
function clearSession(nextMode: Mode): void {
  api.setCsrfToken(null);
  state.mode = nextMode;
  state.bootstrap = null;
  state.guilds = nextMode === "demo" ? DEMO_GUILDS : [];
  state.selectedGuildId = null;
  state.currentModule = "visao-geral";
  state.currentSubId = null;
  state.currentExtraId = null;
  state.favoriteGuildIds = [];
  state.readOnly = nextMode !== "demo";
  state.demo.loggedIn = false;
  state.demo.onboardingDone = false;
  $("#authModal").hidden = true;
  $("#serverModal").hidden = true;
  $("#onboardingModal").hidden = true;
  $("#messageEditorModal").hidden = true;
  editorSession = null;
  $("#workspace").innerHTML = "";
  $("#breadcrumb").innerHTML = "";
  renderSideMenu();
  showHome();
}

/**
 * Convite da Sophia Bot (hero, CTA final e servidor sem a Sophia): abre o
 * authorize oficial do Discord (escopos bot + applications.commands,
 * permissões completas — Administrator, permitir tudo) para o usuário escolher o servidor dele e adicionar
 * a Sophia — sem exigir login no portal. A URL vem do back-end (bootstrap
 * autenticado ou 401 público) e é validada fail-closed; sem URL válida,
 * avisa em vez de mandar a um formulário inválido. Login SSO continua só
 * autenticação (identify/guilds), nunca convite.
 */
function invite(): void {
  const url = inviteUrl(state.bootstrap?.invite_url ?? state.authConfig?.invite_url);
  if (url) {
    window.open(url, "_blank", "noopener");
    return;
  }
  toast(
    state.mode === "demo"
      ? t("Convite do bot: fluxo separado do login (demonstração).")
      : t("O convite da Sophia ainda está sendo configurado neste ambiente. Tente de novo em instantes."),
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

function chooseServer(): void {
  const list = $("#serverList");
  const banner = state.mode === "demo" && state.demo.onboardingDone
    ? `<div class="casa-banner"><span>🏠 ${t("Você já está na")} <strong>${t("Casa da Sophia")}</strong>!</span></div>`
    : `<div class="casa-banner"><span>🏠 ${t("Você ainda não está na")} <strong>${t("Casa da Sophia")}</strong>! ${t("Entre para novidades, ajuda e eventos.")}</span>
       <button class="btn btn-pink" id="casaEnter">${t("Entrar")}</button></div>`;
  const configurable = state.guilds.filter((g) => g.sophia_present).length;
  const identityHead = `<p class="identity-row server-identity">${avatarHtml(currentIdentity(), "identity-avatar")}<span><strong>${esc(identityLabel(currentIdentity()))}</strong><br><small>${esc(currentIdentity().handle)}</small></span></p>`;
  if (!state.guilds.length) {
    list.innerHTML = identityHead + banner + `<p>${t("Você ainda não administra nenhum servidor. Convide a Sophia para um servidor seu para começar.")}</p>`;
  } else {
    // Cards em 2 colunas: ícone, nome, papel, favorito e ação — referência
    // visual enviada pela Rebeca, com identidade própria da Sophia.
    list.innerHTML = identityHead + banner + `
      <p class="server-count">${t("{configurable} servidor(es) configurável(is) de {total} no total", { configurable, total: state.guilds.length })}</p>
      <div class="server-grid">${sortFavoritesFirst(state.guilds, new Set(state.favoriteGuildIds)).map((guild) => {
        const favorite = state.favoriteGuildIds.includes(guild.id);
        return `
        <article class="server-card">
          <button class="fav-star" data-favorite-guild="${esc(guild.id)}"
            aria-label="${esc(t(favorite ? "Desfavoritar {name}" : "Favoritar {name}", { name: guild.name }))}" aria-pressed="${favorite}">${favorite ? "★" : "☆"}</button>
          ${guild.icon_url ? `<img class="server-icon" src="${esc(guild.icon_url)}" alt="">` : `<span class="server-icon" aria-hidden="true">🦉</span>`}
          <strong>${esc(guild.name)}</strong>
          <small>${t(guildAccess(guild).profile)} · ${t(guild.sophia_present ? "Sophia ativa" : "Sophia ainda não está aqui")}</small>
          ${guild.sophia_present
            ? `<button class="btn btn-pink" data-enter-guild="${esc(guild.id)}">${t("Configurar")}</button>`
            : `<button class="btn btn-ghost" data-invite-guild="${esc(guild.id)}">${t("Convidar a Sophia")}</button>`}
        </article>`; }).join("")}</div>`;
  }
  const wasOpen = !$("#serverModal").hidden;
  if (wasOpen) enhanceAccessibility($("#serverModal")); else openModal("#serverModal");
  document.querySelector("#casaEnter")?.addEventListener("click", () => {
    $("#serverModal").hidden = true;
    openOnboarding();
  });
}

/**
 * Favorito persistido no servidor (PR nº 35): salva a lista completa com
 * CSRF e recarrega o estado para validar salvar/recarregar. Sem
 * persistência local paralela; no demo, só memória sinalizada.
 */
async function toggleFavorite(guildId: string): Promise<void> {
  const next = toggleFavoriteGuildId(state.favoriteGuildIds, guildId);
  if (state.mode !== "auth") {
    state.favoriteGuildIds = next;
    chooseServer();
    document.querySelector<HTMLElement>(`[data-favorite-guild="${CSS.escape(guildId)}"]`)?.focus();
    return;
  }
  const star = document.querySelector<HTMLButtonElement>(`[data-favorite-guild="${CSS.escape(guildId)}"]`);
  if (star) star.disabled = true;
  try {
    await api.saveState({ favorite_guild_ids: next });
    const reloaded = await api.getState();
    state.favoriteGuildIds = normalizeFavoriteGuildIds(reloaded.state.favorite_guild_ids);
    if (state.bootstrap) state.bootstrap.state = reloaded.state;
    renderBreadcrumb(reloaded.breadcrumb);
    chooseServer();
    document.querySelector<HTMLElement>(`[data-favorite-guild="${CSS.escape(guildId)}"]`)?.focus();
    toast(t(next.includes(guildId) ? "Favorito salvo no servidor ⭐" : "Favorito removido e salvo ⭐"));
  } catch (error) {
    if (star) star.disabled = false;
    handleApiError(error, t("Não foi possível salvar o favorito."));
  }
}

async function enterGuild(guildId: string): Promise<void> {
  const guild = state.guilds.find((g) => g.id === guildId);
  if (!guild?.sophia_present) {
    toast(t("A Sophia ainda não está neste servidor — convide-a primeiro."));
    return;
  }
  state.selectedGuildId = guildId;
  refreshAuthChrome();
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
      state.favoriteGuildIds = normalizeFavoriteGuildIds(saved.state.favorite_guild_ids);
      renderBreadcrumb(saved.breadcrumb);
    } catch (error) {
      handleApiError(error, "Não foi possível salvar o servidor selecionado.");
    }
  }
  await openModule(state.currentModule);
}

function renderGuildSelect(): void {
  renderSideMenu();
}

function renderBreadcrumb(items: BreadcrumbItem[]): void {
  const nav = $("#breadcrumb");
  nav.innerHTML = items.map((item, index) => {
    const text = item.id === "servidor" ? item.label : t(item.label);
    const label = item.current
      ? `<span aria-current="page">${esc(text)}</span>`
      : `<button data-breadcrumb="${esc(item.id)}">${esc(text)}</button>`;
    return `${index ? '<span aria-hidden="true">›</span>' : ""}${label}`;
  }).join("");
}

function handleApiError(error: unknown, fallback: string): void {
  if (error instanceof ApiError) {
    if (error.status === 401) {
      // Sessão perdida: limpar perfil/permissões/CSRF e exigir a jornada.
      clearSession("public");
      toast(t("Sessão encerrada. Alterações não salvas foram descartadas; entre de novo com o Discord."));
      return;
    }
    if (error.status === 403) state.readOnly = true;
    toast(error.message);
    return;
  }
  toast(t(fallback));
}

/* ---------------- Painel: menu lateral + módulo à direita ---------------- */

/** Seções futuras do menu (equivalentes Sophia das referências visuais,
 * identidade própria). Sem back-end ainda: abrem estado vazio honesto. */
const EXTRA_SECTIONS: Array<{ title: string; items: Array<[string, string, string]> }> = [
  { title: "Sua conta", items: [
    ["seus-servidores", "🗂️", "Seus servidores"],
    ["premium-pessoal", "💎", "Premium pessoal"],
    ["sophia-de-bolso", "📱", "Sophia de Bolso"],
    ["dispositivos-sessoes", "🔐", "Dispositivos e sessões"],
    ["sair", "🚪", "Sair"],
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
  { title: "Conta e comunidade", items: [
    ["par-ideal", "💞", "Par ideal"],
    ["reputacoes", "⭐", "Reputações"],
    ["chaves-api", "🔑", "Chaves de API"],
    ["diretrizes", "📜", "Diretrizes da comunidade"],
  ]},
];

function renderSideMenu(): void {
  const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
  const canManage = state.mode === "demo" || (guild ? guildAccess(guild).canManage : false);
  const catalog = state.mode === "auth" ? (state.bootstrap?.modules ?? null) : null;
  const header = guild ? `
    <div class="server-head">
      ${guild.icon_url
        ? `<img class="server-head-icon" src="${esc(guild.icon_url)}" alt="">`
        : `<span class="server-head-icon" aria-hidden="true">${esc(guildInitials(guild.name))}</span>`}
      <strong class="server-head-name">${esc(guild.name)}</strong>
      <small>${esc(t(guildAccess(guild).profile))} · ${esc(t(guild.sophia_present ? "Sophia ativa" : "Sophia ainda não está aqui"))}</small>
      <button class="back-user-panel" data-back-user-panel>‹ ${esc(t("Voltar ao Painel de Usuário"))}</button>
      <label class="guild-label" for="guildSelect"><span>${esc(t("Trocar servidor"))}</span>
        <select id="guildSelect">${state.guilds.filter((g) => g.sophia_present)
          .map((g) => `<option value="${esc(g.id)}" ${g.id === state.selectedGuildId ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select>
      </label>
    </div>` : `
    <div class="server-head"><span class="server-head-icon" aria-hidden="true">🦉</span>
      <strong class="server-head-name">Sophia</strong>
      <small>${esc(t("Escolha um servidor para continuar."))}</small></div>`;
  const serverNav = visibleServerNav(
    { canManage, readOnly: state.readOnly, demo: state.mode === "demo" }, catalog,
  ).map((section) => `
    ${section.title ? `<p class="side-section">${esc(t(section.title))}</p>` : ""}
    ${section.items.map((item) => {
      const active = item.kind === "extra"
        ? item.id === state.currentExtraId
        : item.moduleId === state.currentModule && !state.currentExtraId
          && (item.subId ? item.subId === state.currentSubId || !state.currentSubId : true);
      const attrs = item.kind === "extra"
        ? `data-extra="${esc(item.id)}"`
        : `data-module="${esc(item.moduleId ?? "")}"${item.subId ? ` data-nav-sub="${esc(item.subId)}"` : ""}`;
      const head = `<button ${attrs} class="${active ? "active" : ""}" ${active ? 'aria-current="page"' : ""}
        ${item.enabled ? "" : "disabled"} title="${esc(item.reason ? t(item.reason) : t(item.label))}">
        <span aria-hidden="true">${esc(item.icon)}</span> ${esc(t(item.label))}${item.comingSoon && state.mode === "auth" ? ` <span class="badge-soon">${esc(t("em breve"))}</span>` : ""}${!item.enabled && item.reason ? ` <span class="badge-soon">${esc(t(item.reason))}</span>` : ""}</button>`;
      if (!active || item.kind !== "module" || !item.moduleId) return head;
      const subs = visibleSubfunctions(item.moduleId, {
        canManage, readOnly: state.readOnly, demo: state.mode === "demo",
        status: catalog?.find((c) => c.id === item.moduleId)?.status,
      }).map((sub) => `<button data-subfunction="${esc(sub.id)}" data-sub-module="${esc(item.moduleId ?? "")}"
          class="subfunction ${sub.id === state.currentSubId ? "active" : ""}"
          ${sub.id === state.currentSubId ? 'aria-current="true"' : ""}
          ${sub.enabled ? "" : "disabled"} title="${esc(sub.reason ? t(sub.reason) : t(sub.label))}">
          ${sub.write ? "✏️" : "👁️"} ${esc(t(sub.label))}${sub.enabled ? "" : ` <span class="badge-soon">${esc(t(sub.reason ?? "Somente leitura"))}</span>`}
        </button>`).join("");
      return head + subs;
    }).join("")}`).join("");
  const extras = EXTRA_SECTIONS.map((section) => `
    <p class="side-section">${esc(t(section.title))}</p>
    ${section.items.map(([id, icon, label]) =>
      `<button data-extra="${id}" class="${id === state.currentExtraId ? "active" : ""}" ${id === state.currentExtraId ? 'aria-current="page"' : ""}>${icon} ${esc(t(label))}${["notificacoes", "insignias", "colecoes"].includes(id) ? ` <span class="badge-new">${t("NOVO!")}</span>` : ""}${state.mode === "auth" && !["seus-servidores", "premium-pessoal", "dispositivos-sessoes", "sair"].includes(id) ? ` <span class="badge-soon">${t("em breve")}</span>` : ""}</button>`).join("")}`).join("");
  const footer = `
    <div class="side-footer">
      <button class="side-user" data-session aria-label="${esc(t("Sessão do portal"))}: ${esc(currentIdentity().displayName)} (${esc(currentIdentity().handle)})" title="${esc(currentIdentity().displayName)} (${esc(currentIdentity().handle)})">
        ${avatarHtml(currentIdentity(), "side-avatar")}
        <span class="side-user-text"><strong>${esc(identityLabel(currentIdentity()))}</strong><small>${esc(currentIdentity().handle)}</small></span>
      </button>
      <button class="side-theme" data-theme-toggle aria-pressed="${currentDark}" aria-label="${esc(t("Alternar tema claro/escuro"))}">${currentDark ? SUN_ICON : MOON_ICON} ${esc(t("Tema"))}</button>
    </div>`;
  $("#sideMenu").innerHTML = header + serverNav + extras + footer;
}

const SERVER_EXTRA_LABELS: Record<string, string> = {
  "parceiros": "Parceiros da Sophia",
  "bau-estrelas": "Baú de Estrelas",
  "comandos-sophia": "Comandos da Sophia",
  "comandos-prefixo": "Comandos por Prefixo",
  "canais-comandos": "Canais de Comandos",
  "comandos-personalizados": "Comandos Personalizados",
  "contador-membros": "Contador de Membros",
  "experiencia": "Experiência",
  "alertas-sociais": "Alertas Sociais",
  "eventos-sophia": "Eventos da Sophia",
  "loja-bugigangas": "Loja de Bugigangas",
  "sugestoes": "Sugestões", "enquetes": "Enquetes",
  "lembretes": "Lembretes e Aniversários",
  "verificacao": "Verificação e Antirraid", "ranking": "Ranking de XP",
};
const EXTRA_LABELS: Record<string, string> = {
  ...Object.fromEntries(
    EXTRA_SECTIONS.flatMap((sec) => sec.items.map(([id, , label]) => [id, label])),
  ),
  ...SERVER_EXTRA_LABELS,
};

function shopGrid(kind?: string): string {
  const items = SHOP_ITEMS.filter((i) => !kind || i.kind === kind);
  return `<p class="subtitle">⭐ ${t("Saldo")}: <strong>${state.demo.stars} ${t("Estrelas")}</strong> (${t("demonstração")})</p>
    <div class="panel-grid">${items.map((item) => `
      <article class="card"><h3>${item.icon} ${esc(t(item.name))}</h3>
      <p class="price">${item.price} ⭐</p>
      ${state.demo.ownedItems.includes(item.id)
        ? `<button class="btn btn-ghost" disabled>${t("Já é seu ✅")}</button>`
        : `<button class="btn btn-pink" data-buy-item="${item.id}">${t("Comprar")}</button>`}
      </article>`).join("")}</div>`;
}

function extraDemoView(id: string): string {
  const d = state.demo;
  switch (id) {
    case "sophia-de-bolso":
      return `<h2>📱 ${t("Sophia de Bolso")}</h2><p class="subtitle">🧪 Demonstração — comandos fora do servidor.</p>
        <div class="cards">${COMMANDS.map(([c, desc]) => `<article class="card"><h3>${esc(c)}</h3><p>${esc(desc)}</p></article>`).join("")}</div>`;
    case "lojinha":
      return `<h2>🛍️ ${t("Lojinha de Estrelas")}</h2>${shopGrid()}`;
    case "recompensa-diaria":
      return `<h2>🎁 ${t("Recompensa diária")}</h2><p class="subtitle">🧪 Demonstração.</p>
        <article class="card"><p class="metric">+${DAILY_REWARD} ⭐</p>
        <p>${t("Saldo atual")}: <strong>${d.stars} Estrelas</strong></p>
        <button class="btn btn-pink" id="claimDaily" ${d.dailyClaimed ? "disabled" : ""}>${d.dailyClaimed ? t("Resgatado hoje ✅") : t("Resgatar recompensa")}</button></article>`;
    case "notificacoes":
      return `<h2>🔔 ${t("Notificações")}</h2><p class="subtitle">🧪 Demonstração — escolha o que quer receber.</p>
        <div class="panel-grid">${NOTIFICATION_OPTIONS.map(([key, icon, label]) => `
          <article class="card"><h3>${icon} ${esc(t(label))}</h3>
          ${demoSwitch(`notif-${key}`, t("Receber avisos"), t(d.notifications.has(key) ? "Ativado" : "Desativado"))}</article>`).join("")}</div>`;
    case "layout-perfil":
    case "background-perfil":
    case "predefinicoes-perfil": {
      const field = id === "layout-perfil" ? "layout" : id === "background-perfil" ? "background" : "preset";
      const options = field === "layout" ? ["Clássico", "Compacto", "Vitrine"]
        : field === "background" ? ["Padrão Sophia", "Galáxia Violeta", "Biblioteca da Sophia"]
        : ["Nenhuma", "Geek", "Sonhadora", "Minimalista"];
      return `<h2>${esc(t(EXTRA_LABELS[id] ?? id))}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
        <div class="panel-grid"><article class="card"><h3>${t("Escolher")}</h3>
          <label for="profileChoice">${t("Opção")}</label><select class="inline" id="profileChoice">
          ${options.map((o) => `<option ${d.profile[field] === o ? "selected" : ""}>${esc(o)}</option>`).join("")}</select>
          <button class="btn btn-pink" id="saveProfileChoice">${t("Salvar")}</button></article>
          <article class="card"><h3>${t("Prévia do perfil")}</h3><div class="embed">
          <span class="tag">${t("Sophia · perfil")}</span><h3 class="identity-row">${avatarHtml(currentIdentity(), "identity-avatar")} ${esc(identityLabel(currentIdentity()))}</h3><p><small>${esc(currentIdentity().handle)}</small></p>
          <p>${t("Layout:")} ${esc(t(d.profile.layout))} · ${t("Fundo:")} ${esc(t(d.profile.background))} · ${t("Predefinição:")} ${esc(t(d.profile.preset))}</p>
          <p>⭐ ${d.stars} Estrelas · ${d.ownedItems.length} item(ns)</p></div></article></div>`;
    }
    case "insignias":
      return `<h2>🏅 ${t("Insígnias")}</h2>${shopGrid("insignia")}`;
    case "colecoes":
      return `<h2>🧺 ${t("Coleções")}</h2>${shopGrid("colecao")}`;
    case "lojinha-itens":
      return `<h2>🧸 ${t("Lojinha de itens")}</h2>${shopGrid("item")}`;
    case "mascotes":
      return `<h2>🦉 ${t("Mascotes da Sophia")}</h2><p class="subtitle">🧪 Demonstração. Mascote atual: <strong>${esc(d.profile.mascot)}</strong></p>${shopGrid("mascote")}`;
    case "par-ideal":
      return `<h2>💞 ${t("Par ideal")}</h2><p class="subtitle">🧪 Demonstração — comando /ship.</p>
        <article class="card"><label for="shipA">${t("Primeira pessoa")}</label><input type="text" id="shipA" placeholder="@alguem">
        <label for="shipB">${t("Segunda pessoa")}</label><input type="text" id="shipB" placeholder="@outra-pessoa">
        <label for="shipValue">${t("Valor personalizado (opcional, 0–100)")}</label><input type="text" id="shipValue" placeholder="Ex.: 100">
        <button class="btn btn-pink" id="shipCalc">${t("Calcular 💞")}</button>
        <p class="metric" id="shipResult"></p></article>`;
    case "reputacoes":
      return `<h2>⭐ ${t("Reputações")}</h2><p class="subtitle">🧪 Demonstração.</p>
        <article class="card"><table><tr><th>${t("Membro")}</th><th>${t("Pontos")}</th><th></th></tr>
        ${d.reputations.map((r, i) => `<tr><td>${esc(r.user)}</td><td>${r.points}</td>
          <td><button class="btn btn-ghost" data-rep-up="${i}">+1 ⭐</button></td></tr>`).join("")}
        </table></article>`;
    case "chaves-api":
      return `<h2>🔑 ${t("Chaves de API")}</h2><p class="subtitle">🧪 Demonstração — nenhuma chave real é gerada aqui.</p>
        <article class="card"><label for="apiKeyName">${t("Nome da chave")}</label><input type="text" id="apiKeyName" placeholder="Ex.: meu-bot">
        <button class="btn btn-pink" id="apiKeyCreate">${t("Gerar chave de demonstração")}</button>
        ${d.apiKeys.map((k) => `<div class="row row-soft"><span>🔑 ${esc(k.name)}<small>${esc(k.masked)}</small></span></div>`).join("")}
        <p><small>${t("Com back-end, chaves reais serão mostradas uma única vez e guardadas só como hash.")}</small></p></article>`;
    case "diretrizes":
      return `<h2>📜 ${t("Diretrizes da comunidade")}</h2><article class="card">
        <ol><li>${t("Respeite todas as pessoas da comunidade.")}</li>
        <li>${t("Sem spam, flood ou divulgação sem permissão da equipe.")}</li>
        <li>${t("Sem conteúdo inadequado, discurso de ódio ou links falsos.")}</li>
        <li>${t("Use os canais certos e leia as regras de cada servidor.")}</li></ol>
        <button class="btn btn-pink" data-demo-toast="Diretrizes aceitas (demonstração) ✅">${t("Li e concordo")}</button></article>`;
    case "parceiros":
      return `<h2>💞 ${t("Parceiros da Sophia")}</h2><p class="subtitle">🧪 ${t("Demonstração")} — ${t("comunidades parceiras de exemplo, sem dado real.")}</p>
        <div class="panel-grid">
          <article class="card"><h3>🦉 ${t("Casa da Sophia")}</h3><p>${t("Comunidade oficial: novidades, ajuda e eventos.")}</p></article>
          <article class="card"><h3>🎮 MAB GEEK</h3><p>${t("Primeira comunidade a usar a Sophia no dia a dia.")}</p></article>
        </div>`;
    case "bau-estrelas":
      return `<h2>⭐ ${t("Baú de Estrelas")}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
        <article class="card"><p class="metric">⭐ ${d.stars}</p>
        <p>${t("Recompensas da comunidade guardadas no baú deste servidor.")}</p>
        <button class="btn btn-pink" id="claimLoot" ${d.lootClaimed ? "disabled" : ""}>${d.lootClaimed ? t("Baú já aberto hoje ✅") : t("Abrir baú (+150 Estrelas)")}</button></article>`;
    case "comandos-sophia": {
      const categories = ["Todas", ...COMMAND_CATEGORIES];
      const found = filterCommands(d.commandQuery, d.commandCategory);
      const groups = groupCommandsByCategory(found);
      const demo = state.mode === "demo";
      const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
      const canManage = demo || (guild ? guildAccess(guild).canManage : false);
      const realCommands = !demo && state.guildCommandsGuildId === state.selectedGuildId
        ? state.guildCommands : null;
      const prefix = demo ? d.prefix : (realCommands?.prefix || guild?.config?.prefix || d.prefix);
      const commandsEnabled = demo
        ? (d.toggles["commands-global"] ?? true)
        : (realCommands?.commands_enabled ?? guild?.config?.commands_enabled ?? true);
      const globalAccess = demo || (canManage && !state.readOnly && Boolean(guild?.config));
      const toggleAccess = commandToggleAccess({
        demo, canManage, readOnly: state.readOnly,
      });
      const commandCard = (c: CatalogCommand): string => {
        const key = commandToggleKey(state.selectedGuildId, c.name);
        const enabled = !d.disabledCommands.has(key);
        const synonyms = commandSynonymsWithPrefix(c, prefix);
        const kindLabel = c.kind === "slash" ? null
          : c.kind === "context-user" ? "Menu de contexto do usuário"
          : "Menu de contexto da mensagem";
        return `<article class="card command-card">
          <div class="command-card-head">
            <h3><code>${esc(c.name)}</code></h3>
            <label class="switch">
              <input type="checkbox" data-cmd-toggle="${esc(c.name)}"
                aria-label="${esc(t("Ativar ou desativar"))} ${esc(c.name)}"
                ${enabled ? "checked" : ""} ${demo && toggleAccess.enabled ? "" : "disabled"}>
              <span></span>
            </label>
          </div>
          <p>${esc(t(c.description))}</p>
          ${synonyms.length ? `<p class="command-synonyms"><strong>${t("Sinônimos")}:</strong> ${
            synonyms.map((syn) => `<code>${esc(syn)}</code>`).join(", ")}</p>` : ""}
          <p class="command-badges">
            ${kindLabel ? `<span class="badge-soon">${esc(t(kindLabel))}</span>` : ""}
            ${c.pocket ? `<span class="badge-pocket">📱 ${t("Disponível na Sophia de Bolso")}</span>` : ""}
            <span class="badge-soon">${esc(t(demo
              ? (enabled ? "Ativado neste servidor" : "Desativado neste servidor")
              : "Planejado — ainda não é comando real do bot"))}</span>
            <button type="button" class="btn btn-ghost" data-cmd-test="${esc(c.name)}">${t("Testar comando")}</button>
          </p>
        </article>`;
      };
      return `<h2>⌨️ ${t("Comandos da Sophia")}</h2>
        <p class="subtitle">${demo ? `🧪 ${t("Demonstração")} — ` : ""}${t("Controle quais comandos da Sophia estão disponíveis neste servidor.")}</p>
        <article class="card command-intro">
          <p>${t("Comandos desativados que estão disponíveis pela Sophia de Bolso (comandos no privado) ainda poderão ser usados neste servidor se a pessoa tiver a Sophia instalada na conta; sem a permissão de usar aplicativos externos no canal, a resposta aparece de forma efêmera.")}</p>
          <h3>${t("Sem tempo? Pule diretamente para uma categoria!")}</h3>
          <nav class="command-shortcuts" aria-label="${esc(t("Categorias de comandos"))}">
            ${categories.map((c) => `<button type="button" data-cmd-category="${esc(c)}"
              class="${c === d.commandCategory ? "active" : ""}"
              ${c === d.commandCategory ? 'aria-current="true"' : ""}>${esc(t(c))}</button>`).join("")}
          </nav>
          <div class="filter-row">
            <label for="cmdSearch">${t("Buscar")}
              <input type="search" id="cmdSearch" value="${esc(d.commandQuery)}"
                placeholder="/sophia ping, webhook, avatar…" autocomplete="off"></label>
            <label for="cmdCategory">${t("Categoria")}
              <select id="cmdCategory">${categories.map((c) =>
                `<option value="${esc(c)}" ${c === d.commandCategory ? "selected" : ""}>${esc(t(c))}</option>`).join("")}</select></label>
          </div>
          <p role="status">${found.length} ${t("comando(s) encontrado(s)")}</p>
          ${toggleAccess.enabled ? "" : `<p><small>🔒 ${esc(t(toggleAccess.reason ?? "Somente leitura"))}</small></p>`}
          <div class="row row-soft"><span>${t("Comandos neste servidor")}<small>${demo
            ? t("Demonstração: muda só em memória.")
            : t("Liga/desliga geral salvo na configuração do servidor (commands_enabled).")}</small></span>
            <label class="switch"><input type="checkbox" id="commandsGlobal"
              aria-label="${esc(t("Comandos neste servidor"))}"
              ${commandsEnabled ? "checked" : ""} ${globalAccess ? "" : "disabled"}><span></span></label></div>
          ${globalAccess ? "" : `<p><small>🔒 ${esc(t(!canManage
            ? "Sem permissão de gestão neste servidor"
            : state.readOnly ? "Somente leitura"
            : "Configuração do servidor ainda não carregada."))}</small></p>`}
          <h3>${t("Testar um comando")}</h3>
          <p><small>${t("Simulação no painel: nada é postado no Discord. O teste respeita o prefixo, o liga/desliga geral e os toggles deste servidor.")}</small></p>
          <div class="filter-row">
            <label for="cmdTestInput">${t("Comando")}
              <input type="text" id="cmdTestInput" value="${esc(d.commandTestInput)}"
                placeholder="/sophia ping ou ${esc(prefix)}ping" autocomplete="off"></label>
            <button type="button" class="btn btn-pink" id="cmdTestRun">${t("Testar")}</button>
          </div>
          <div id="cmdTestResult" role="status" aria-live="polite">${d.commandTestResult
            ? `<article class="card"><p><strong>${esc(t("Resposta simulada"))}:</strong> ${esc(t(d.commandTestResult.reply))}</p></article>`
            : ""}</div>
        </article>
        ${demo ? "" : `<article class="card">
          <h3>${t("Comandos reais do bot neste servidor")}</h3>
          <p><small>${t("Catálogo e estado vêm do servidor por guild_id (GET/PUT /commands); o front não guarda toggle local.")}</small></p>
          ${state.guildCommandsError ? `<p role="status">⚠️ ${esc(state.guildCommandsError)}</p>`
            : !realCommands ? `<p role="status">${t("Carregando catálogo do servidor…")}</p>`
            : `<div class="command-list">${realCommands.commands.map((c) => `
              <article class="card command-card"><div class="command-card-head">
                <h3><code>/${esc(c.id)}</code> · <code>${esc(prefix)}${esc(c.id)}</code></h3>
                <label class="switch"><input type="checkbox" data-real-cmd-toggle="${esc(c.id)}"
                  aria-label="${esc(t("Ativar ou desativar"))} ${esc(c.label)}"
                  ${c.enabled ? "checked" : ""} ${toggleAccess.enabled ? "" : "disabled"}><span></span></label></div>
                <p>${esc(t(c.description))}</p>
                <p><small>${esc(t(c.category))} · <code>${esc(c.usage)}</code> · ${esc(t(c.enabled ? "Ativado neste servidor" : "Desativado neste servidor"))}</small></p>
              </article>`).join("")}</div>`}
        </article>`}
        <article class="card">
          <h3>🖼️ <code>${EMBED_COMMAND.slash}</code> · <code>${esc(prefix)}${EMBED_COMMAND.prefixSynonym}</code></h3>
          <p>${t("Cria e publica uma embed personalizada (título, descrição, campos, imagem, rodapé e cor) no canal.")}</p>
          <p><small>✅ ${esc(t(EMBED_COMMAND.backendRequirement))}</small></p>
          <p><small>${t("Permissão de quem invoca")}: ${esc(t(EMBED_COMMAND.permission))} · ${t("Parâmetros")}: ${EMBED_COMMAND.parameters.map((param) => `<code>${esc(param.name)}</code>`).join(", ")}</small></p>
          <h4>${t("Prévia — embed de boas-vindas")}</h4>
          ${messagePreviewHtml(welcomeEmbedExample(), placeholderContext())}
        </article>
        ${groups.map((group) => `<section class="command-group" aria-labelledby="cmd-cat-${esc(group.category)}">
          <h3 id="cmd-cat-${esc(group.category)}">${esc(t(group.category))}</h3>
          <div class="command-list">${group.commands.map(commandCard).join("")}</div>
        </section>`).join("")
          || `<article class="card"><p>${t("Nenhum comando encontrado.")}</p></article>`}`;
    }
    case "comandos-prefixo":
      return `<h2>➕ ${t("Comandos por Prefixo")}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
        <article class="card"><label for="prefixInput">${t("Prefixo do servidor")}</label>
        <input type="text" id="prefixInput" value="${esc(d.prefix)}" maxlength="5">
        <p>${t("Prévia")}: <code id="prefixPreview">${esc(d.prefix)}ajuda</code> · ${t("comandos de barra (/) continuam funcionando.")}</p>
        <button class="btn btn-pink" id="savePrefix">${t("Salvar prefixo")}</button></article>`;
    case "canais-comandos": {
      if (state.mode !== "demo") {
        const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
        const canManage = guild ? guildAccess(guild).canManage : false;
        const write = canManage && !state.readOnly;
        const current = guild?.config?.mention_channel_id == null
          ? "" : String(guild.config.mention_channel_id);
        const channels = state.mentionChannelsGuildId === state.selectedGuildId
          ? state.mentionChannels : [];
        return `<h2>#️⃣ ${t("Canais de Comandos")}</h2>
          <p class="subtitle">${t("Anti-spam de menção: a Sophia só responde a menção e ajuda completa no canal escolhido; sem canal, silêncio no servidor.")}</p>
          <article class="card">
            <label for="mentionChannel">${t("Canal de menção e ajuda (mention_channel_id)")}</label>
            <select class="inline" id="mentionChannel" ${write ? "" : "disabled"}>
              <option value="" ${current === "" ? "selected" : ""}>${t("Nenhum — não responder a menções")}</option>
              ${channels.map((c) => `<option value="${esc(c.id)}" ${c.id === current ? "selected" : ""}>#${esc(c.name)}</option>`).join("")}
              ${current && !channels.some((c) => c.id === current)
                ? `<option value="${esc(current)}" selected>#${esc(current)}</option>` : ""}
            </select>
            <div class="row row-soft"><span>${t("Responder a menções neste canal")}<small>${t("mention_reply_enabled na configuração do servidor; cooldown de 30s por canal no bot.")}</small></span>
              <label class="switch"><input type="checkbox" id="mentionReplyEnabled"
                ${guild?.config?.mention_reply_enabled ? "checked" : ""} ${write ? "" : "disabled"}><span></span></label></div>
            ${write ? "" : `<p><small>🔒 ${esc(t(canManage ? "Somente leitura" : "Sem permissão de gestão neste servidor"))}</small></p>`}
          </article>`;
      }
      const channels = ["#geral", "#comandos", "#anuncios", "#suporte"];
      channels.forEach((ch) => { d.toggles[`cmdchan-${ch}`] = d.commandChannels.has(ch); });
      return `<h2>#️⃣ ${t("Canais de Comandos")}</h2><p class="subtitle">🧪 ${t("Demonstração")} — ${t("onde a Sophia responde a comandos.")}</p>
        <article class="card">${channels.map((ch) =>
          demoSwitch(`cmdchan-${ch}`, ch, t(d.commandChannels.has(ch) ? "Comandos liberados" : "Comandos bloqueados"))).join("")}</article>`;
    }
    case "comandos-personalizados": {
      const limit = PLAN_LIMITS.gratis.customCommands;
      const full = !withinPlanLimit(d.customCommands.length, limit);
      return `<h2>&lt;/&gt; ${t("Comandos Personalizados")}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
        <div class="panel-grid"><article class="card"><h3>${t("Comandos criados")} (${d.customCommands.length}/${limit} ${t("no plano Grátis")})</h3>
          ${d.customCommands.map((c, i) => `<div class="row row-soft"><span><code>/${esc(c.name)}</code><small>${esc(c.reply)}</small></span>
            <span><button class="btn btn-ghost" data-custom-edit="${i}">✏️</button>
            <button class="btn btn-ghost" data-custom-delete="${i}" aria-label="${esc(t("Excluir"))} /${esc(c.name)}">🗑️</button></span></div>`).join("")}
          ${full ? `<p>⚠️ ${t("Limite do plano Grátis atingido; Premium libera mais comandos.")}</p>` : ""}
          </article>
          <article class="card"><h3>${t("Criar comando")}</h3>
          <label for="customName">${t("Nome do comando")}</label><input type="text" id="customName" placeholder="Ex.: site">
          <label for="customReply">${t("Resposta da Sophia")}</label><textarea id="customReply" rows="3"></textarea>
          <button class="btn btn-pink" id="createCustom" ${full ? "disabled" : ""}>${t("Criar comando")}</button></article></div>`;
    }
    case "contador-membros":
      return `<h2>🔢 ${t("Contador de Membros")}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
        <p class="subtitle">${t("Plano Grátis")}: 1/${PLAN_LIMITS.gratis.memberCounters} ${t("contador")} · Básico: ${PLAN_LIMITS.basico.memberCounters} · Completo: ${t("Ilimitado")}</p>
        <div class="panel-grid"><article class="card">
          <label for="counterChannel">${t("Canal do contador")}</label><input type="text" id="counterChannel" value="${esc(d.memberCounter.channel)}">
          <label for="counterTemplate">${t("Modelo da mensagem")}</label><input type="text" id="counterTemplate" value="${esc(d.memberCounter.template)}">
          <button class="btn btn-pink" id="saveCounter">${t("Salvar contador")}</button></article>
          <article class="card"><h3>${t("Prévia")}</h3><div class="embed"><span class="tag">Sophia · BOT</span>
          <p>${esc(d.memberCounter.template.replaceAll("{total}", "1.284"))}</p></div></article></div>`;
    case "experiencia":
      return `<h2>🌟 ${t("Experiência")}</h2><p class="subtitle">🧪 ${t("Demonstração")} — ${t("XP por mensagens e em call, unificados.")}</p>
        <div class="panel-grid">
        <article class="card"><h3>${t("Recompensas de XP")}</h3>
          ${demoSwitch("xp-messages", "XP por mensagens", "XP ao conversar nos canais.")}
          ${demoSwitch("xp-voice", "XP em call", "XP por tempo em canais de voz.")}
          <label>${t("XP por mensagem")}</label><input type="number" value="15" min="1">
          <label>${t("XP por minuto em call")}</label><input type="number" value="5" min="1">
          <h4>${t("Cargos por nível")} (${d.levelRoles.length}/${PLAN_LIMITS.gratis.levelRoles} ${t("no plano Grátis")})</h4>
          ${d.levelRoles.map((r) => `<div class="row row-soft"><span>${t("Nível")} ${r.level}<small>${esc(r.role)}</small></span></div>`).join("")}
        </article>
        <article class="card"><h3>${t("Bônus e multiplicadores")}</h3>
          <label>${t("Multiplicador em call")}</label><select class="inline"><option>1×</option><option>1,5×</option><option>2×</option></select>
          <label>${t("Cargo com bônus")}</label><select class="inline"><option>@Premium</option><option>@Veterano</option></select>
          <h4>${t("Bloqueios")}</h4>
          ${demoSwitch("xp-block-channel", "Bloquear XP em #off-topic", "Canal sem ganho de XP.")}
          ${demoSwitch("xp-block-role", "Bloquear XP do cargo @Bot", "Cargo sem ganho de XP.")}
        </article>
        <article class="card"><h3>${t("Mensagem ao subir de nível")}</h3>
          <label>${t("Modelo")} ({usuario}, {nivel})</label>
          <input type="text" id="levelMessage" value="${esc(d.levelMessage)}">
          <div class="embed"><span class="tag">Sophia · BOT</span>
          <p id="levelPreview">${esc(d.levelMessage.replaceAll("{usuario}", "@novo-membro").replaceAll("{nivel}", "10"))}</p></div>
          <button class="btn btn-pink" id="saveLevelMessage">${t("Salvar mensagem")}</button>
        </article>
        <article class="card"><h3>⚠️ ${t("Resetar XP")}</h3>
          <p>${t("Apaga o XP e os níveis de todos os membros. Não tem volta.")}</p>
          <label>${t("Digite RESETAR para confirmar")}</label>
          <input type="text" id="xpResetConfirm" placeholder="RESETAR" ${d.xpResetDone ? "disabled" : ""}>
          <button class="btn btn-pink" id="xpReset" disabled>${d.xpResetDone ? t("XP resetado (demonstração) ✅") : t("Resetar XP de todos")}</button>
        </article></div>`;
    case "alertas-sociais": {
      const limit = 1;
      const full = !withinPlanLimit(d.socialAlerts.length, limit);
      return `<h2>📣 ${t("Alertas Sociais")}</h2>
        <p class="subtitle">🧪 ${t("Demonstração")} — YouTube, Twitch e Bluesky.</p>
        <p class="subtitle">${t("Plano Grátis")}: ${d.socialAlerts.length}/${limit} ${t("canal social")} · Básico: 5 · Completo: ${t("Ilimitado")}</p>
        <div class="panel-grid">
        <article class="card"><h3>${t("Contas conectadas")}</h3>
          ${d.socialAlerts.map((a, i) => `<div class="row row-soft"><span>${a.platform === "YouTube" ? "📺" : a.platform === "Twitch" ? "🔴" : "🦋"} ${esc(a.platform)} · ${esc(a.account)}
            <small>${t("Destino")}: ${esc(a.channel)} — ${esc(a.message.replaceAll("{conta}", a.account).replaceAll("{titulo}", "…").replaceAll("{link}", ""))}</small></span>
            <label class="switch"><input type="checkbox" data-social-toggle="${i}" ${a.on ? "checked" : ""}><span></span></label></div>`).join("")}
          ${full ? `<p>⚠️ ${t("Limite do plano Grátis atingido; Premium libera mais contas.")}</p>` : ""}
        </article>
        <article class="card"><h3>${t("Adicionar conta")}</h3>
          <label>${t("Plataforma")}</label><select class="inline" id="socialPlatform">
            <option>YouTube</option><option>Twitch</option><option>Bluesky</option></select>
          <label>${t("Conta")}</label><input type="text" id="socialAccount" placeholder="@canal">
          <label>${t("Canal de destino")}</label><select class="inline" id="socialChannel">
            <option>#anuncios</option><option>#geral</option><option>#lives</option></select>
          <label>${t("Mensagem")} ({conta}, {titulo}, {link})</label>
          <input type="text" id="socialMessage" value="📣 {conta} postou: {titulo} {link}">
          <div class="embed"><span class="tag">Sophia · BOT</span><p id="socialPreview"></p></div>
          <button class="btn btn-pink" id="addSocial" ${full ? "disabled" : ""}>${t("Adicionar conta")}</button>
        </article></div>`;
    }
    case "eventos-sophia":
      return `<h2>🎉 ${t("Eventos da Sophia")}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
        <div class="panel-grid">
        <article class="card"><h3>${t("Reações do evento")}</h3>
          ${demoSwitch("event-reactions", "Reagir a mensagens", "A Sophia reage com emojis em mensagens do canal.")}
          <label>${t("Emojis")}</label><input type="text" value="🦉 ⭐ 🎉">
          ${demoSwitch("event-mentions", "Responder a menções", "Frases divertidas ao ser mencionada.")}
        </article>
        <article class="card"><h3>🎁 ${t("Drops")}</h3>
          ${demoSwitch("event-drops", "Drops de Estrelas", "Presentes aleatórios para quem pegar primeiro.")}
          <label>${t("Canal dos drops")}</label><select class="inline"><option>#geral</option><option>#eventos</option></select>
          <label>${t("Frequência")}</label><select class="inline">
            <option>${t("A cada 2 horas")}</option><option>${t("A cada 6 horas")}</option><option>${t("1× por dia")}</option></select>
          <label>${t("Valor do drop (Estrelas)")}</label><input type="number" value="50" min="1">
          <button class="btn btn-pink" data-demo-toast="Eventos salvos (demonstração) ✅">${t("Salvar eventos")}</button>
        </article></div>`;
    case "loja-bugigangas":
      return `<h2>🧸 ${t("Loja de Bugigangas")}</h2>
        <p class="subtitle">🧪 ${t("Demonstração")} — ${t("seu saldo")}: <strong>💭 ${d.dreams} ${t("Sonhos")}</strong></p>
        <div class="panel-grid">${d.trinkets.map((item, i) => `
          <article class="card"><h3>${esc(item.name)}</h3>
          <p class="price">💭 ${item.price} <span>${t("Sonhos")}</span></p>
          <button class="btn ${item.owned ? "btn-ghost" : "btn-pink"}" data-trinket="${i}" ${item.owned ? "disabled" : ""}>
            ${item.owned ? t("Já é seu ✅") : t("Comprar com Sonhos")}</button></article>`).join("")}
        </div>`;
    case "sugestoes":
      return `<h2>💡 ${t("Sugestões")}</h2><p class="subtitle">🧪 ${t("Demonstração")} — ${t("ideias da comunidade com votação e moderação.")}</p>
        <div class="panel-grid"><article class="card"><h3>${t("Sugestões da comunidade")}</h3>
        ${d.suggestions.map((x,i)=>`<div class="row row-soft"><span>${esc(x.title)}<small>${esc(x.author)} · ${esc(t(x.status))}</small></span>
          <span><button class="btn ${x.voted?"btn-pink":"btn-ghost"}" data-suggestion-vote="${i}" aria-pressed="${x.voted}">👍 ${x.votes}</button>
          <button class="btn btn-ghost" data-suggestion-status="${i}">${t("Aprovar")}</button></span></div>`).join("")}
        </article><article class="card"><h3>${t("Nova sugestão")}</h3>
        <label for="suggestionTitle">${t("Título")}</label><input type="text" id="suggestionTitle" placeholder="${esc(t("Ex.: canal de estudos"))}">
        <label for="suggestionChannel">${t("Canal")}</label><select class="inline" id="suggestionChannel"><option>#sugestoes</option><option>#geral</option></select>
        <button class="btn btn-pink" id="createSuggestion">${t("Enviar sugestão")}</button>
        <p><small>${t("Com back-end, aprovar/recusar exige gestão neste servidor.")}</small></p></article></div>`;
    case "enquetes": {
      const poll=d.polls[0]!; const total=poll.options.reduce((a,o)=>a+o.votes,0);
      return `<h2>🗳️ ${t("Enquetes")}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
      <div class="panel-grid"><article class="card"><h3>${esc(poll.question)}</h3>
      <p><small>${t("Termina")}: ${esc(poll.ends)} · ${total} ${t("voto(s)")}</small></p>
      ${poll.options.map((o,i)=>`<div class="row row-soft"><span>${esc(o.label)}<small>${o.votes} · ${pollPercent(o.votes,total)}%</small></span>
        <button class="btn ${poll.voted===i?"btn-pink":"btn-ghost"}" data-poll-vote="${i}" aria-pressed="${poll.voted===i}">${t("Votar")}</button></div>
        <progress value="${pollPercent(o.votes,total)}" max="100" aria-label="${esc(o.label)} ${pollPercent(o.votes,total)}%"></progress>`).join("")}
      </article><article class="card"><h3>${t("Criar enquete")}</h3>
      <label for="pollQuestion">${t("Pergunta")}</label><input type="text" id="pollQuestion">
      <label for="pollOptions">${t("Opções (uma por linha)")}</label><textarea id="pollOptions" rows="3"></textarea>
      <label for="pollEnds">${t("Duração")}</label><select class="inline" id="pollEnds"><option>1 ${t("hora")}</option><option>1 ${t("dia")}</option><option>1 ${t("semana")}</option></select>
      <button class="btn btn-pink" id="createPoll">${t("Criar enquete")}</button></article></div>`;
    }
    case "lembretes":
      return `<h2>⏰ ${t("Lembretes e Aniversários")}</h2><p class="subtitle">🧪 ${t("Demonstração")}.</p>
      <div class="panel-grid"><article class="card"><h3>${t("Agendados")}</h3>
      ${d.reminders.map((r,i)=>`<div class="row row-soft"><span>${r.kind==="Aniversário"?"🎂":"⏰"} ${esc(r.title)}<small>${esc(r.when)} · ${esc(r.channel)} · ${esc(t(r.kind))}</small></span>
        <button class="btn btn-ghost" data-reminder-delete="${i}" aria-label="${esc(t("Excluir"))} ${esc(r.title)}">🗑️</button></div>`).join("")}
      </article><article class="card"><h3>${t("Novo lembrete")}</h3>
      <label for="reminderTitle">${t("Título")}</label><input type="text" id="reminderTitle">
      <label for="reminderWhen">${t("Data e hora")} (AAAA-MM-DD HH:MM)</label><input type="text" id="reminderWhen" placeholder="2027-01-10 20:00">
      <label for="reminderKind">${t("Tipo")}</label><select class="inline" id="reminderKind"><option>Lembrete</option><option>Aniversário</option></select>
      <label for="reminderChannel">${t("Canal")}</label><select class="inline" id="reminderChannel"><option>#anuncios</option><option>#geral</option></select>
      <button class="btn btn-pink" id="createReminder">${t("Agendar")}</button></article></div>`;
    case "verificacao":
      return `<h2>✅ ${t("Verificação e Antirraid")}</h2><p class="subtitle">🧪 ${t("Demonstração")} — ${t("entrada segura sem travar quem chega de boa-fé.")}</p>
      <div class="panel-grid"><article class="card"><h3>${t("Verificação de novos membros")}</h3>
      ${demoSwitch("verify-on","Verificação ao entrar","Novo membro confirma antes de falar.")}
      <label>${t("Método")}</label><select class="inline"><option>${t("Botão de confirmação")}</option><option>${t("Pergunta simples")}</option><option>${t("Aprovação da equipe")}</option></select>
      <label>${t("Canal de verificação")}</label><select class="inline"><option>#verificacao</option><option>#boas-vindas</option></select>
      <label>${t("Cargo após verificar")}</label><input type="text" value="@Membro">
      </article><article class="card"><h3>🛡️ ${t("Proteção antirraid")}</h3>
      ${demoSwitch("antiraid-on","Antirraid ativo","Pausa entradas em massa suspeitas.")}
      <label>${t("Entradas por minuto para alertar")}</label><input type="number" value="20" min="1">
      <label>${t("Idade mínima da conta (dias)")}</label><input type="number" value="1" min="0">
      <label>${t("Ação")}</label><select class="inline"><option>${t("Alertar a equipe")}</option><option>${t("Pausar convites")}</option><option>${t("Verificação reforçada")}</option></select>
      <button class="btn btn-pink" data-demo-toast="Verificação salva (demonstração) ✅">${t("Salvar verificação")}</button>
      <p><small>${t("Com back-end, mudanças aqui geram registro de auditoria.")}</small></p></article></div>`;
    case "ranking": {
      const rows=[["@lenda",25,12400],["@veterana",18,8200],["@criativa",12,5100],["@jogador",9,3300]];
      return `<h2>🏆 ${t("Ranking de XP")}</h2><p class="subtitle">🧪 ${t("Demonstração")} — ${t("XP de mensagens e call unificados.")}</p>
      <article class="card"><div class="table-wrap"><table class="compare-table">
      <thead><tr><th scope="col">#</th><th scope="col">${t("Membro")}</th><th scope="col">${t("Nível")}</th><th scope="col">XP</th></tr></thead>
      <tbody>${rows.map((r,i)=>`<tr><td>${["🥇","🥈","🥉","4º"][i]}</td><td>${esc(r[0])}</td><td>${r[1]}</td><td>${Number(r[2]).toLocaleString(currentLocale)}</td></tr>`).join("")}</tbody></table></div>
      <p><small>${t("Somente leitura; configurar XP fica em Experiência.")}</small></p></article>`;
    }
    default:
      return `<h2>${esc(EXTRA_LABELS[id] ?? id)}</h2><p class="subtitle">🧪 Demonstração.</p>`;
  }
}

function bindExtra(id: string): void {
  if (state.mode === "auth" && state.selectedGuildId
    && (id === "comandos-sophia" || id === "canais-comandos")) {
    const guildId = state.selectedGuildId;
    if (id === "comandos-sophia" && state.guildCommandsGuildId !== guildId) {
      state.guildCommandsGuildId = guildId;
      state.guildCommands = null; state.guildCommandsError = null;
      void api.guildCommands(guildId).then((payload) => {
        if (state.selectedGuildId !== guildId) return;
        state.guildCommands = payload;
        const guild = state.guilds.find((g) => g.id === guildId);
        if (guild?.config) {
          guild.config.commands_enabled = payload.commands_enabled;
          guild.config.prefix = payload.prefix;
          guild.config.disabled_commands = payload.disabled_commands;
        }
        if (state.currentExtraId === id) openExtra(id, EXTRA_LABELS[id] ?? id);
      }).catch((error) => {
        state.guildCommandsError = error instanceof ApiError
          ? error.message : "Não foi possível carregar os comandos do servidor.";
        handleApiError(error, state.guildCommandsError);
        if (state.currentExtraId === id && state.mode === "auth") {
          openExtra(id, EXTRA_LABELS[id] ?? id);
        }
      });
    }
    if (id === "canais-comandos" && state.mentionChannelsGuildId !== guildId) {
      state.mentionChannelsGuildId = guildId;
      void api.channels(guildId).then(({ channels }) => {
        state.mentionChannels = channels.map((c) => ({ id: c.id, name: c.name }));
        if (state.currentExtraId === id) openExtra(id, EXTRA_LABELS[id] ?? id);
      }).catch((error) => handleApiError(error, "Não foi possível listar canais."));
    }
  }
  document.querySelectorAll<HTMLInputElement>("[data-real-cmd-toggle]").forEach((input) => {
    input.addEventListener("change", async () => {
      const command = input.dataset.realCmdToggle ?? "";
      if (!state.selectedGuildId) { input.checked = !input.checked; return; }
      input.disabled = true;
      try {
        state.guildCommands = await api.updateGuildCommand(
          state.selectedGuildId, command, input.checked);
        state.guildCommandsGuildId = state.selectedGuildId;
        toast(`/${command} ${input.checked ? t("ativado") : t("desativado")} ${t("neste servidor")} ✅`);
        openExtra(id, EXTRA_LABELS[id] ?? id);
      } catch (error) {
        input.checked = !input.checked; input.disabled = false;
        handleApiError(error, "Não foi possível salvar o comando.");
      }
    });
  });
  document.querySelector<HTMLSelectElement>("#mentionChannel")?.addEventListener("change", async (e) => {
    const select = e.target as HTMLSelectElement;
    const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
    if (!guild || !state.selectedGuildId) return;
    try {
      const { config } = await api.updateConfig(state.selectedGuildId,
        { mention_channel_id: select.value || null });
      guild.config = config;
      toast(select.value ? t("Canal de menção salvo ✅") : t("Menções desligadas neste servidor"));
      openExtra(id, EXTRA_LABELS[id] ?? id);
    } catch (error) {
      handleApiError(error, "Não foi possível salvar o canal de menção.");
      openExtra(id, EXTRA_LABELS[id] ?? id);
    }
  });
  document.querySelector<HTMLInputElement>("#mentionReplyEnabled")?.addEventListener("change", async (e) => {
    const input = e.target as HTMLInputElement;
    const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
    if (!guild || !state.selectedGuildId) { input.checked = !input.checked; return; }
    try {
      const { config } = await api.updateConfig(state.selectedGuildId,
        { mention_reply_enabled: input.checked });
      guild.config = config;
      toast(input.checked ? t("Resposta a menções ativada ✅") : t("Resposta a menções desativada"));
    } catch (error) {
      input.checked = !input.checked;
      handleApiError(error, "Não foi possível salvar a resposta a menções.");
    }
  });
  document.querySelectorAll<HTMLElement>("[data-suggestion-vote]").forEach((b)=>b.addEventListener("click",()=>{
    const i=Number(b.dataset.suggestionVote); const x=state.demo.suggestions[i]; if(x) state.demo.suggestions[i]=voteSuggestion(x);
    openExtra(id, EXTRA_LABELS[id] ?? id);
  }));
  document.querySelectorAll<HTMLElement>("[data-suggestion-status]").forEach((b)=>b.addEventListener("click",()=>{
    const x=state.demo.suggestions[Number(b.dataset.suggestionStatus)]; if(x) x.status="Aprovada";
    toast(t("Sugestão aprovada (demonstração) 💡")); openExtra(id, EXTRA_LABELS[id] ?? id);
  }));
  document.querySelector("#createSuggestion")?.addEventListener("click",()=>{
    const title=$<HTMLInputElement>("#suggestionTitle").value.trim(); if(!title){toast(t("Escreva a sugestão."));return;}
    state.demo.suggestions.unshift({title,author:currentIdentity().handle,votes:0,voted:false,status:"Em análise"});
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelectorAll<HTMLElement>("[data-poll-vote]").forEach((b)=>b.addEventListener("click",()=>{
    const poll=state.demo.polls[0]!; const i=Number(b.dataset.pollVote);
    if(poll.voted!==null && poll.options[poll.voted]) poll.options[poll.voted]!.votes=Math.max(0,poll.options[poll.voted]!.votes-1);
    poll.voted=i; poll.options[i]!.votes++; openExtra(id, EXTRA_LABELS[id] ?? id);
  }));
  document.querySelector("#createPoll")?.addEventListener("click",()=>{
    const q=$<HTMLInputElement>("#pollQuestion").value.trim();
    const opts=$<HTMLTextAreaElement>("#pollOptions").value.split("\n").map(x=>x.trim()).filter(Boolean);
    if(!q||opts.length<2){toast(t("Pergunta e ao menos 2 opções."));return;}
    state.demo.polls=[{question:q,ends:$<HTMLSelectElement>("#pollEnds").value,voted:null,options:opts.map(label=>({label,votes:0}))}];
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelector("#createReminder")?.addEventListener("click",()=>{
    const title=$<HTMLInputElement>("#reminderTitle").value.trim();
    const when=$<HTMLInputElement>("#reminderWhen").value.trim();
    if(!validReminder(title,when)){toast(t("Título e data AAAA-MM-DD HH:MM."));return;}
    state.demo.reminders.push({title,when,channel:$<HTMLSelectElement>("#reminderChannel").value,kind:$<HTMLSelectElement>("#reminderKind").value});
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelectorAll<HTMLElement>("[data-reminder-delete]").forEach((b)=>b.addEventListener("click",()=>{
    state.demo.reminders.splice(Number(b.dataset.reminderDelete),1); openExtra(id, EXTRA_LABELS[id] ?? id);
  }));

  document.querySelectorAll<HTMLButtonElement>("[data-buy-item]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const result = buyItem(state.demo.stars, state.demo.ownedItems, btn.dataset.buyItem ?? "");
      state.demo.stars = result.balance;
      state.demo.ownedItems = result.owned;
      toast(result.message);
      openExtra(id, EXTRA_LABELS[id] ?? id);
    });
  });
  document.querySelectorAll<HTMLInputElement>("[data-demo-toggle]").forEach((input) => {
    input.addEventListener("change", () => {
      const key = input.dataset.demoToggle ?? "";
      state.demo.toggles[key] = input.checked;
      if (key.startsWith("cmdchan-")) {
        const channel = key.slice(8);
        if (input.checked) state.demo.commandChannels.add(channel);
        else state.demo.commandChannels.delete(channel);
      }
      if (key.startsWith("notif-")) {
        const notif = key.slice(6);
        if (input.checked) state.demo.notifications.add(notif);
        else state.demo.notifications.delete(notif);
      }
      toast(input.checked ? "Ativado ✅" : "Desativado");
    });
  });
  document.querySelectorAll<HTMLButtonElement>("[data-demo-toast]").forEach((btn) => {
    btn.addEventListener("click", () => toast(btn.dataset.demoToast ?? ""));
  });
  document.querySelector("#claimDaily")?.addEventListener("click", () => {
    const result = claimDaily(state.demo.stars, state.demo.dailyClaimed);
    state.demo.stars = result.balance;
    state.demo.dailyClaimed = result.claimed;
    toast(result.message);
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelector("#saveProfileChoice")?.addEventListener("click", () => {
    const value = $<HTMLSelectElement>("#profileChoice").value;
    if (id === "layout-perfil") state.demo.profile.layout = value;
    if (id === "background-perfil") state.demo.profile.background = value;
    if (id === "predefinicoes-perfil") state.demo.profile.preset = value;
    toast(t("Perfil atualizado (demonstração) ✅"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelector("#shipCalc")?.addEventListener("click", () => {
    const a = $<HTMLInputElement>("#shipA").value.trim();
    const b = $<HTMLInputElement>("#shipB").value.trim();
    const raw = $<HTMLInputElement>("#shipValue").value.trim();
    if (!a || !b) { toast(t("Informe as duas pessoas.")); return; }
    const key = [a.toLowerCase(), b.toLowerCase()].sort().join("+");
    if (raw) state.demo.shipOverrides[key] = Number(raw);
    $("#shipResult").textContent = `${shipScore(a, b, state.demo.shipOverrides)}% 💞`;
  });
  document.querySelectorAll<HTMLButtonElement>("[data-rep-up]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const rep = state.demo.reputations[Number(btn.dataset.repUp)];
      if (rep) rep.points += 1;
      openExtra(id, EXTRA_LABELS[id] ?? id);
    });
  });
  document.querySelector("#apiKeyCreate")?.addEventListener("click", () => {
    const name = $<HTMLInputElement>("#apiKeyName").value.trim() || "minha-chave";
    state.demo.apiKeys.push({ name, masked: "sophia_demo_••••••••" });
    toast(t("Chave de demonstração gerada 🔑"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelector("#cmdSearch")?.addEventListener("input", (e) => {
    state.demo.commandQuery = (e.target as HTMLInputElement).value;
    const pos = (e.target as HTMLInputElement).selectionStart;
    openExtra(id, EXTRA_LABELS[id] ?? id);
    const input = $<HTMLInputElement>("#cmdSearch");
    input.focus(); input.setSelectionRange(pos, pos);
  });
  document.querySelector("#cmdCategory")?.addEventListener("change", (e) => {
    state.demo.commandCategory = (e.target as HTMLSelectElement).value;
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelectorAll<HTMLButtonElement>("[data-cmd-category]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.demo.commandCategory = btn.dataset.cmdCategory ?? "Todas";
      openExtra(id, EXTRA_LABELS[id] ?? id);
    });
  });
  const runCommandTest = (value: string): void => {
    const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
    const demo = state.mode === "demo";
    const disabledNames = new Set([...state.demo.disabledCommands]
      .filter((key) => key.startsWith(`${state.selectedGuildId ?? "sem-servidor"}:`))
      .map((key) => key.slice(key.indexOf(":") + 1)));
    state.demo.commandTestInput = value;
    state.demo.commandTestResult = simulateCommandTest(value, {
      prefix: demo ? state.demo.prefix
        : (state.guildCommands?.prefix || guild?.config?.prefix || state.demo.prefix),
      disabledNames: demo ? disabledNames
        : new Set(state.guildCommandsGuildId === state.selectedGuildId
          ? state.guildCommands?.disabled_commands ?? [] : []),
      commandsEnabled: demo
        ? (state.demo.toggles["commands-global"] ?? true)
        : (state.guildCommands?.commands_enabled
          ?? guild?.config?.commands_enabled ?? true),
    });
    openExtra(id, EXTRA_LABELS[id] ?? id);
    document.querySelector<HTMLInputElement>("#cmdTestInput")?.focus();
  };
  document.querySelector("#cmdTestRun")?.addEventListener("click", () => {
    runCommandTest($<HTMLInputElement>("#cmdTestInput").value);
  });
  document.querySelector("#cmdTestInput")?.addEventListener("keydown", (e) => {
    if ((e as KeyboardEvent).key === "Enter") {
      runCommandTest((e.target as HTMLInputElement).value);
    }
  });
  document.querySelectorAll<HTMLButtonElement>("[data-cmd-test]").forEach((btn) => {
    btn.addEventListener("click", () => runCommandTest(btn.dataset.cmdTest ?? ""));
  });
  document.querySelector<HTMLInputElement>("#commandsGlobal")?.addEventListener("change", async (e) => {
    const input = e.target as HTMLInputElement;
    if (state.mode === "demo") {
      state.demo.toggles["commands-global"] = input.checked;
      toast(input.checked ? t("Comandos ativados (demonstração) ✅")
        : t("Comandos desativados (demonstração)"));
      openExtra(id, EXTRA_LABELS[id] ?? id);
      return;
    }
    const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
    if (!guild || !state.selectedGuildId) { input.checked = !input.checked; return; }
    try {
      const { config } = await api.updateConfig(state.selectedGuildId,
        { commands_enabled: input.checked });
      guild.config = config;
      toast(input.checked ? t("Comandos ativados neste servidor ✅")
        : t("Comandos desativados neste servidor"));
      openExtra(id, EXTRA_LABELS[id] ?? id);
    } catch (error) {
      input.checked = !input.checked;
      handleApiError(error, "Não foi possível salvar o liga/desliga de comandos.");
    }
  });
  document.querySelectorAll<HTMLInputElement>("[data-cmd-toggle]").forEach((input) => {
    input.addEventListener("change", () => {
      if (state.mode !== "demo") return;
      const name = input.dataset.cmdToggle ?? "";
      const key = commandToggleKey(state.selectedGuildId, name);
      if (input.checked) state.demo.disabledCommands.delete(key);
      else state.demo.disabledCommands.add(key);
      toast(`${name} ${input.checked ? t("ativado") : t("desativado")} (${t("demonstração")})`);
      openExtra(id, EXTRA_LABELS[id] ?? id);
      document.querySelector<HTMLInputElement>(
        `[data-cmd-toggle="${CSS.escape(name)}"]`)?.focus();
    });
  });
  document.querySelector("#prefixInput")?.addEventListener("input", (e) => {
    const el = $("#prefixPreview");
    if (el) el.textContent = `${(e.target as HTMLInputElement).value || "s!"}ajuda`;
  });
  document.querySelectorAll<HTMLElement>("[data-custom-delete]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.demo.customCommands.splice(Number(btn.dataset.customDelete), 1);
      toast(t("Comando excluído (demonstração) 🗑️"));
      openExtra(id, EXTRA_LABELS[id] ?? id);
    });
  });
  document.querySelectorAll<HTMLElement>("[data-custom-edit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const cmd = state.demo.customCommands[Number(btn.dataset.customEdit)];
      if (!cmd) return;
      $<HTMLInputElement>("#customName").value = cmd.name;
      $<HTMLTextAreaElement>("#customReply").value = cmd.reply;
      state.demo.customCommands.splice(Number(btn.dataset.customEdit), 1);
      toast(t("Editando comando: salve para aplicar (demonstração)."));
    });
  });
  document.querySelector("#levelMessage")?.addEventListener("input", (e) => {
    const el = $("#levelPreview");
    if (el) el.textContent = (e.target as HTMLInputElement).value
      .replaceAll("{usuario}", "@novo-membro").replaceAll("{nivel}", "10");
  });
  document.querySelector("#saveLevelMessage")?.addEventListener("click", () => {
    state.demo.levelMessage = $<HTMLInputElement>("#levelMessage").value;
    toast(t("Mensagem de nível salva (demonstração) ✅"));
  });
  document.querySelector("#xpResetConfirm")?.addEventListener("input", (e) => {
    $<HTMLButtonElement>("#xpReset").disabled =
      (e.target as HTMLInputElement).value.trim() !== "RESETAR";
  });
  document.querySelector("#xpReset")?.addEventListener("click", () => {
    state.demo.xpResetDone = true;
    toast(t("XP resetado (demonstração) 🌟"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  const socialPreview = () => {
    const el = $("#socialPreview");
    if (el) el.textContent = $<HTMLInputElement>("#socialMessage").value
      .replaceAll("{conta}", $<HTMLInputElement>("#socialAccount").value || "@canal")
      .replaceAll("{titulo}", "Live de hoje!")
      .replaceAll("{link}", "https://…");
  };
  ["#socialMessage", "#socialAccount"].forEach((sel) =>
    document.querySelector(sel)?.addEventListener("input", socialPreview));
  socialPreview();
  document.querySelectorAll<HTMLInputElement>("[data-social-toggle]").forEach((input) => {
    input.addEventListener("change", () => {
      const alert = state.demo.socialAlerts[Number(input.dataset.socialToggle)];
      if (alert) alert.on = input.checked;
      toast(`Alerta ${input.checked ? t("ativado") : t("desativado")} (${t("demonstração")})`);
    });
  });
  document.querySelector("#addSocial")?.addEventListener("click", () => {
    const account = $<HTMLInputElement>("#socialAccount").value.trim();
    if (!account) { toast(t("Informe a conta.")); return; }
    state.demo.socialAlerts.push({
      platform: $<HTMLSelectElement>("#socialPlatform").value,
      account,
      channel: $<HTMLSelectElement>("#socialChannel").value,
      message: $<HTMLInputElement>("#socialMessage").value,
      on: true,
    });
    toast(t("Conta adicionada (demonstração) 📣"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelectorAll<HTMLElement>("[data-trinket]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = state.demo.trinkets[Number(btn.dataset.trinket)];
      if (!item || item.owned) return;
      if (state.demo.dreams < item.price) { toast(t("Sonhos insuficientes 💭")); return; }
      state.demo.dreams -= item.price;
      item.owned = true;
      toast(`${item.name} comprado com Sonhos (demonstração) 🧸`);
      openExtra(id, EXTRA_LABELS[id] ?? id);
    });
  });
  document.querySelector("#claimLoot")?.addEventListener("click", () => {
    if (state.demo.lootClaimed) return;
    state.demo.lootClaimed = true;
    state.demo.stars += 150;
    toast(t("+150 Estrelas do baú ⭐ (demonstração)"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelector("#savePrefix")?.addEventListener("click", () => {
    const value = $<HTMLInputElement>("#prefixInput").value.trim();
    if (!value) { toast(t("Informe um prefixo.")); return; }
    state.demo.prefix = value;
    toast(t("Prefixo salvo (demonstração) ✅"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelector("#createCustom")?.addEventListener("click", () => {
    const name = $<HTMLInputElement>("#customName").value.trim().replace(/^\//, "");
    const reply = $<HTMLTextAreaElement>("#customReply").value.trim();
    if (!name || !reply) { toast(t("Informe nome e resposta do comando.")); return; }
    if (!withinPlanLimit(state.demo.customCommands.length, PLAN_LIMITS.gratis.customCommands)) {
      toast(t("Limite do plano Grátis atingido.")); return;
    }
    state.demo.customCommands.unshift({ name, reply });
    toast(t("Comando criado (demonstração) ✅"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
  document.querySelector("#saveCounter")?.addEventListener("click", () => {
    state.demo.memberCounter = {
      channel: $<HTMLInputElement>("#counterChannel").value.trim() || "#contador",
      template: $<HTMLInputElement>("#counterTemplate").value.trim() || "👥 Somos {total} membros!",
    };
    toast(t("Contador salvo (demonstração) ✅"));
    openExtra(id, EXTRA_LABELS[id] ?? id);
  });
}

function subfunctionBar(id: string): string {
  const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
  const subs = visibleSubfunctions(id, {
    canManage: state.mode === "demo" || (guild ? guildAccess(guild).canManage : false),
    readOnly: state.readOnly, demo: state.mode === "demo",
  });
  if (!subs.length) return "";
  return `<div class="subfunction-bar" role="group" aria-label="${esc(t("Subfuncionalidades"))}">${
    subs.map((sub) => `<span class="subfunction-chip">${sub.write ? "✏️" : "👁️"} ${esc(t(sub.label))}${
      sub.enabled ? "" : ` · ${esc(t(sub.reason ?? "Somente leitura"))}`}</span></button>`).join("")
  }</div>`;
}

let pendingRevoke: { kind: "one"; id: string; label: string } | { kind: "all"; keepCurrent: boolean } | null = null;

async function renderSessions(): Promise<void> {
  const workspace = $("#workspace");
  let sessions: Array<{ id: string; device_label: string; current: boolean; last_seen_at: number; expires_at?: number }>;
  if (state.mode === "demo") {
    sessions = state.demo.sessions;
  } else {
    try {
      // Bootstrap já traz sessions; GET confirma a lista atual do servidor.
      const contract = await api.sessions();
      if (state.bootstrap) state.bootstrap.sessions = contract;
      sessions = contract.sessions;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        clearSession("public");
        toast(t("Sessão expirada. Entre de novo com o Discord para continuar."));
        return;
      }
      handleApiError(error, "Não foi possível listar as sessões.");
      sessions = state.bootstrap?.sessions?.sessions ?? [];
    }
  }
  const fmt = (epoch?: number) => epoch
    ? new Date(epoch * 1000).toLocaleString(currentLocale) : "—";
  const confirmBox = pendingRevoke ? `
    <article class="card confirm-box" role="alertdialog" aria-labelledby="revokeTitle" aria-describedby="revokeDesc">
      <h3 id="revokeTitle">⚠️ ${t("Confirmar revogação")}</h3>
      <p id="revokeDesc">${pendingRevoke.kind === "one"
        ? `${t("Encerrar a sessão")} <strong>${esc(pendingRevoke.label)}</strong>? ${t("Esse dispositivo precisará entrar de novo.")}`
        : pendingRevoke.keepCurrent
          ? t("Encerrar todas as outras sessões, mantendo esta?")
          : t("Encerrar todas as sessões, incluindo esta? Você precisará entrar de novo.")}</p>
      <div class="onboarding-actions">
        <button class="btn btn-ghost" id="revokeCancel">${t("Cancelar")}</button>
        <button class="btn btn-pink" id="revokeConfirm">${t("Sim, encerrar")}</button>
      </div>
    </article>` : "";
  workspace.innerHTML = `
    <h2>🔐 ${t("Dispositivos e sessões")}</h2>
    <p class="subtitle">${state.mode === "demo" ? `🧪 ${t("Demonstração")} — ` : ""}${t("Sessões ativas da sua conta. Revogar não apaga configurações salvas.")}</p>
    ${confirmBox}
    <div class="panel-grid">${sessions.map((session) => `
      <article class="card ${session.current ? "session-current" : ""}">
        <h3>${session.current ? "🟢" : "💻"} ${esc(session.device_label)}
          ${session.current ? `<span class="badge-new">${t("Sessão atual")}</span>` : ""}</h3>
        <p>${t("Último uso")}: ${esc(fmt(session.last_seen_at))}<br>
        ${session.expires_at ? `${t("Expira em")}: ${esc(fmt(session.expires_at))}` : ""}</p>
        <button class="btn ${session.current ? "btn-ghost" : "btn-pink"}" data-revoke="${esc(session.id)}"
          data-revoke-label="${esc(session.device_label)}">${t(session.current ? "Encerrar esta sessão" : "Encerrar sessão")}</button>
      </article>`).join("") || `<article class="card"><p>${t("Nenhuma sessão ativa.")}</p></article>`}
    </div>
    ${sessions.length > 1 ? `<div class="onboarding-actions">
      <button class="btn btn-ghost" id="revokeAllKeep">${t("Encerrar outras sessões")}</button>
      <button class="btn btn-pink" id="revokeAll">${t("Encerrar todas as sessões")}</button></div>` : ""}`;
  enhanceAccessibility(workspace);
  workspace.querySelectorAll<HTMLElement>("[data-revoke]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pendingRevoke = { kind: "one", id: btn.dataset.revoke ?? "", label: btn.dataset.revokeLabel ?? "" };
      void renderSessions().then(() => $("#revokeConfirm")?.focus());
    });
  });
  $("#revokeAllKeep")?.addEventListener("click", () => {
    pendingRevoke = { kind: "all", keepCurrent: true };
    void renderSessions().then(() => $("#revokeConfirm")?.focus());
  });
  $("#revokeAll")?.addEventListener("click", () => {
    pendingRevoke = { kind: "all", keepCurrent: false };
    void renderSessions().then(() => $("#revokeConfirm")?.focus());
  });
  $("#revokeCancel")?.addEventListener("click", () => {
    pendingRevoke = null;
    void renderSessions();
  });
  $("#revokeConfirm")?.addEventListener("click", () => void confirmRevoke());
}

async function confirmRevoke(): Promise<void> {
  const pending = pendingRevoke;
  pendingRevoke = null;
  if (!pending) return;
  if (state.mode === "demo") {
    if (pending.kind === "one") {
      const wasCurrent = state.demo.sessions.find((x) => x.id === pending.id)?.current;
      state.demo.sessions = state.demo.sessions.filter((x) => x.id !== pending.id);
      if (wasCurrent) { clearSession("demo"); toast(t("Sessão encerrada (demonstração).")); return; }
    } else if (pending.keepCurrent) {
      state.demo.sessions = state.demo.sessions.filter((x) => x.current);
    } else {
      state.demo.sessions = [];
      clearSession("demo");
      toast(t("Todas as sessões encerradas (demonstração)."));
      return;
    }
    toast(t("Sessão revogada (demonstração) ✅"));
    await renderSessions();
    return;
  }
  try {
    if (pending.kind === "one") {
      const result = await api.revokeSession(pending.id);
      if (result.current) {
        clearSession("public");
        toast(t("Sessão encerrada. Entre de novo com o Discord para continuar."));
        return;
      }
      toast(t("Sessão revogada ✅"));
    } else {
      const result = await api.revokeAllSessions(pending.keepCurrent);
      if (result.current_revoked) {
        clearSession("public");
        toast(t("Todas as sessões encerradas. Entre de novo com o Discord."));
        return;
      }
      toast(t("Outras sessões encerradas ✅"));
    }
    await renderSessions();
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      clearSession("public");
      toast(t("Sessão expirada. Entre de novo com o Discord para continuar."));
      return;
    }
    handleApiError(error, "Não foi possível revogar a sessão.");
    await renderSessions();
  }
}

function openExtra(id: string, label: string): void {
  if (id === "seus-servidores") { chooseServer(); return; }
  if (id === "premium-pessoal") { void openModule("plano"); return; }
  if (id === "sair") { void logout(); return; }
  if (id === "dispositivos-sessoes") {
    state.currentExtraId = id;
    pendingRevoke = null;
    renderSideMenu();
    void renderSessions();
    return;
  }
  state.currentExtraId = id;
  renderSideMenu();
  if ((id === "comandos-sophia" || id === "canais-comandos") && state.mode !== "demo") {
    // Catálogo do produto (não é dado do servidor): pode exibir com back-end.
    $("#workspace").innerHTML = subfunctionBar(id) + extraDemoView(id);
    enhanceAccessibility($("#workspace"));
    bindExtra(id);
    return;
  }
  if (state.mode === "demo") {
    $("#workspace").innerHTML = subfunctionBar(id) + extraDemoView(id);
    enhanceAccessibility($("#workspace"));
    bindExtra(id);
    return;
  }
  // Com back-end e sem endpoint desta seção: vazio honesto, somente leitura.
  $("#workspace").innerHTML = `<h2>${esc(t(label))}</h2>
    <p class="subtitle">${t("Em breve na Sophia, com identidade própria.")}</p>
    <article class="card"><h3>🚧 ${t("Aguardando back-end")}</h3>
    <p>${t("Esta seção está na matriz de funcionalidades e ainda não tem endpoint por guild_id. Nenhum dado fictício é exibido como real; quando o back-end liberar, ela abre aqui com os dados da sua conta.")}</p>
    <button class="btn btn-ghost" disabled>${t("Somente leitura")}</button></article>`;
  enhanceAccessibility($("#workspace"));
}

/* ---------------- Onboarding da Casa da Sophia ---------------- */

let onboardingStep: OnboardingStep = "convite";
let onboardingRulesRead = false;

function openOnboarding(): void {
  onboardingStep = "convite";
  onboardingRulesRead = false;
  renderOnboarding();
  openModal("#onboardingModal");
}

function renderOnboarding(): void {
  const demo = state.mode === "demo";
  const body = $("#onboardingBody");
  const note = demo ? `<p class="subtitle">🧪 ${t("Demonstração — nenhum dado real.")}</p>` : "";
  const next = (label: string, disabled = false): string =>
    `<div class="onboarding-actions"><button class="btn btn-ghost" id="onbBack">${t("Voltar")}</button>
     <button class="btn btn-discord" id="onbNext" ${disabled ? "disabled" : ""}>${t(label)}</button></div>`;
  switch (onboardingStep) {
    case "convite":
      body.innerHTML = `<h2 id="onboardingTitle">🏠 ${t("Casa da Sophia")}</h2>${note}
        <p>${t("A Sophia convidou você para a comunidade oficial: novidades, ajuda, eventos e bastidores do projeto.")}</p>
        ${demo ? `<p>🟢 342 ${t("online")} · 👥 1.284 ${t("membros (exemplo)")}</p>`
               : `<p>${t("Os números reais da comunidade virão do back-end.")}</p>`}
        ${next("Aceitar convite →")}`;
      break;
    case "contas":
      body.innerHTML = `<h2 id="onboardingTitle">${t("Conecte suas contas")}</h2>${note}
        <p>${t("Opcional: vincule contas externas para cargos e avisos.")}</p>
        ${[["twitch", "🟣 Twitch"], ["youtube", "🔴 YouTube"]].map(([key, label]) => `
          <div class="row row-soft"><span>${label}
          <small>${t(demo && state.demo.connectedAccounts[key] ? "Conectado ✅" : "Não conectado")}</small></span>
          <button class="btn btn-ghost" data-connect-account="${key}" ${demo ? "" : "disabled"}>
          ${t(demo && state.demo.connectedAccounts[key] ? "Desconectar" : "Conectar")}</button></div>`).join("")}
        ${demo ? "" : `<p><small>${t("Com back-end, a conexão abrirá o fluxo oficial de cada plataforma.")}</small></p>`}
        ${next("Próximo →")}`;
      break;
    case "avisos":
      body.innerHTML = `<h2 id="onboardingTitle">${t("Esteja por dentro ✨")}</h2>${note}
        <p>${t("Escolha todas as opções que se aplicam.")}</p>
        <div class="panel-grid">${NOTIFICATION_OPTIONS.map(([key, icon, label]) => `
          <article class="card"><h3>${icon} ${esc(t(label))}</h3>
          <label class="switch"><input type="checkbox" data-onb-notif="${key}"
            ${demo && state.demo.notifications.has(key) ? "checked" : ""} ${demo ? "" : "disabled"}><span></span></label></article>`).join("")}</div>
        ${next("Próximo →")}`;
      break;
    case "regras":
      body.innerHTML = `<h2 id="onboardingTitle">${t("Regras da Casa 📜")}</h2>${note}
        <article class="card"><ol>
        <li>${t("Respeite todas as pessoas; lembre que do outro lado há uma pessoa.")}</li>
        <li>${t("Sem spam, flood ou divulgação sem permissão da equipe.")}</li>
        <li>${t("Sem conteúdo inadequado, ódio, assédio ou links falsos.")}</li>
        <li>${t("Evite CAIXA ALTA desnecessária e use os canais certos.")}</li></ol>
        <label><input type="checkbox" id="onbRules" ${onboardingRulesRead ? "checked" : ""}>
        ${t("Li e concordo com as regras")}</label></article>
        ${next("Terminar 🎉", !onboardingCanFinish(onboardingRulesRead))}`;
      break;
    case "boas-vindas": {
      const avisos = demo ? state.demo.notifications.size : 0;
      const contas = demo
        ? Object.entries(state.demo.connectedAccounts).filter(([, v]) => v).map(([k]) => k).join(", ") || t("nenhuma")
        : "—";
      body.innerHTML = `<h2 id="onboardingTitle">${t("Bem-vindo(a) à Casa da Sophia! 🦉")}</h2>${note}
        <p>${t("Resumo: contas conectadas")} <strong>${esc(contas)}</strong> · ${avisos} ${t("aviso(s) escolhido(s) · regras aceitas ✅")}</p>
        <div class="embed"><span class="tag">Sophia · BOT</span>
        <h3>👋 ${t("Que bom te ver por aqui!")}</h3>
        <p>${t("Leia as")} <strong>#regras</strong>, ${t("tire dúvidas no")} <strong>#faq</strong>, ${t("peça ajuda em")} <strong>#suporte</strong>, ${t("acompanhe")} <strong>#status</strong> e <strong>#novidades</strong>, ${t("sugira ideias em")} <strong>#sugestoes-e-bugs</strong> ${t("e compartilhe sua arte em")} <strong>#fan-art</strong>.</p>
        <p>${t("Comandos em destaque:")} <strong>/limpar</strong> · <strong>/ship</strong> · <strong>/ajuda</strong></p></div>
        <div class="onboarding-actions"><span></span>
        <button class="btn btn-pink" id="onbFinish">${t("Concluir")}</button></div>`;
      break;
    }
  }
  enhanceAccessibility(body);
  document.querySelector("#onbBack")?.addEventListener("click", () => {
    const steps: OnboardingStep[] = ["convite", "contas", "avisos", "regras", "boas-vindas"];
    onboardingStep = steps[Math.max(0, steps.indexOf(onboardingStep) - 1)] ?? "convite";
    renderOnboarding();
  });
  document.querySelector("#onbNext")?.addEventListener("click", () => {
    onboardingStep = nextOnboardingStep(onboardingStep);
    renderOnboarding();
  });
  document.querySelector("#onbFinish")?.addEventListener("click", () => {
    if (state.mode === "demo") state.demo.onboardingDone = true;
    $("#onboardingModal").hidden = true;
    toast(t("Você já está na Casa da Sophia! 🏠"));
    chooseServer();
  });
  document.querySelectorAll<HTMLButtonElement>("[data-connect-account]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.connectAccount ?? "";
      state.demo.connectedAccounts[key] = !state.demo.connectedAccounts[key];
      renderOnboarding();
    });
  });
  document.querySelectorAll<HTMLInputElement>("[data-onb-notif]").forEach((input) => {
    input.addEventListener("change", () => {
      const key = input.dataset.onbNotif ?? "";
      if (input.checked) state.demo.notifications.add(key);
      else state.demo.notifications.delete(key);
    });
  });
  document.querySelector<HTMLInputElement>("#onbRules")?.addEventListener("change", (e) => {
    onboardingRulesRead = (e.target as HTMLInputElement).checked;
    renderOnboarding();
  });
}

async function openModule(moduleId: ModuleId, subId: string | null = null): Promise<void> {
  state.currentModule = moduleId;
  state.currentSubId = subId;
  state.currentExtraId = null;
  renderSideMenu();
  const workspace = $("#workspace");
  const label = MODULES.find((m) => m.id === moduleId)?.label ?? moduleId;

  if (state.mode === "auth") {
    const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
    const visible = visibleModuleIds(
      MODULES.map((m) => m.id), state.bootstrap?.modules ?? null,
      guild ? guildAccess(guild).canManage : false,
    );
    if (state.selectedGuildId && !visible.some((m) => m.id === moduleId)) {
      state.readOnly = true;
      renderSideMenu();
      workspace.innerHTML = `<h2>${esc(t(label))}</h2>
        <article class="card"><h3>${t("Somente leitura")}</h3>
        <p>${t("Seu perfil neste servidor não libera esta funcionalidade. É preciso ser dono, Administrador ou ter Gerenciar servidor, com a Sophia presente.")}</p></article>`;
      enhanceAccessibility(workspace);
      return;
    }
  }

  if (state.mode === "demo") {
    renderBreadcrumb([
      { id: "inicio", label: "Início", path: "/", current: false },
      { id: "painel-de-controle", label: "Painel de controle", path: "/painel", current: false },
      { id: "servidor", label: selectedGuildName(), path: "/painel", current: false },
      { id: moduleId, label, path: "/painel", current: true },
    ]);
    workspace.innerHTML = demoView(moduleId);
    prependSubfunctionBar(moduleId);
    enhanceAccessibility(workspace);
    bindDemo(moduleId);
    if (moduleId === "plano") bindPremium(() => void openModule("plano"));
    if (moduleId === "registros") bindAudit(DEMO_AUDIT, () => void openModule("registros"));
    return;
  }

  if (!state.selectedGuildId) {
    workspace.innerHTML = `<h2>${esc(t(label))}</h2><p class="subtitle">${t("Escolha um servidor para continuar.")}</p>`;
    return;
  }
  workspace.innerHTML = `<h2>${esc(t(label))}</h2><p class="subtitle">${t("Carregando dados do servidor…")}</p>`;
  try {
    const envelope = await api.module(state.selectedGuildId, moduleId);
    state.readOnly = envelope.data === null;
    renderBreadcrumb(envelope.breadcrumb);
    workspace.innerHTML = realView(moduleId, envelope);
    prependSubfunctionBar(moduleId);
    enhanceAccessibility(workspace);
    bindReal(moduleId, envelope);
  } catch (error) {
    if (error instanceof ApiError && error.status === 403) {
      state.readOnly = true;
      workspace.innerHTML = `<h2>${esc(t(label))}</h2>
        <article class="card"><h3>${t("Somente leitura")}</h3>
        <p>${esc(error.message)} ${t("Seu perfil neste servidor não libera esta funcionalidade. É preciso ser dono, Administrador ou ter Gerenciar servidor, com a Sophia presente.")}</p></article>`;
      return;
    }
    handleApiError(error, "Não foi possível carregar o módulo.");
    if (state.mode === "auth") {
      workspace.innerHTML = `<h2>${esc(t(label))}</h2><article class="card"><p>${t("Não foi possível carregar agora. Tente de novo em instantes.")}</p></article>`;
    }
  }
}

function prependSubfunctionBar(moduleId: ModuleId): void {
  const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
  const subs = visibleSubfunctions(moduleId, {
    canManage: state.mode === "demo" || (guild ? guildAccess(guild).canManage : false),
    readOnly: state.readOnly, demo: state.mode === "demo",
    status: state.bootstrap?.modules.find((m) => m.id === moduleId)?.status,
  });
  if (!subs.length) return;
  $("#workspace").insertAdjacentHTML("afterbegin", `
    <nav class="subfunctions" aria-label="${esc(t("Subfuncionalidades"))}">
      ${subs.map((sub) => `<button data-subfunction="${esc(sub.id)}" data-sub-module="${moduleId}"
        class="btn ${sub.id === state.currentSubId ? "btn-pink" : "btn-ghost"}"
        ${sub.id === state.currentSubId ? 'aria-current="true"' : ""}
        ${sub.enabled ? "" : "disabled"} title="${esc(sub.reason ? t(sub.reason) : t(sub.label))}">
        ${sub.write ? "✏️" : "👁️"} ${esc(t(sub.label))}</button>`).join("")}
    </nav>`);
}

function selectedGuildName(): string {
  return state.guilds.find((g) => g.id === state.selectedGuildId)?.name ?? "Servidor";
}

function emptyState(label: string, reason?: string): string {
  return `<h2>${esc(t(label))}</h2><p class="subtitle">${t("Em breve neste servidor.")}</p>
    <article class="card"><h3>🚧 ${t("Módulo em construção")}</h3>
    <p>${esc(t(reason ?? "Módulo ainda sem back-end; nenhum dado real a exibir."))}</p>
    <p>${t("Assim que o back-end liberar, os dados reais aparecem aqui — sem métricas fictícias.")}</p></article>`;
}

let billingCycle: BillingCycle = "mensal";
let lastAuditRows: AuditRow[] = [];

function premiumView(demo: boolean): string {
  const toggle = `<div class="billing-toggle" role="group" aria-label="${esc(t("Período de cobrança"))}">
    <button data-billing="mensal" class="${billingCycle === "mensal" ? "active" : ""}" aria-pressed="${billingCycle === "mensal"}">${t("Mensal")}</button>
    <button data-billing="anual" class="${billingCycle === "anual" ? "active" : ""}" aria-pressed="${billingCycle === "anual"}">${t("Anual")} <span class="badge-new">-20%</span></button>
  </div>`;
  const cards = PREMIUM_PLANS.map((plan) => `
    <article class="card ${plan.recommended ? "featured" : ""}">
      ${plan.recommended ? `<span class="badge-new">${t("RECOMENDADO")}</span>` : ""}
      <h3>${esc(t(plan.label))}</h3>
      <p class="price">R$ ${formatBrl(planMonthlyPrice(plan, billingCycle))}<span>/${t("mês")}</span></p>
      <p>${billingCycle === "anual"
        ? `${t("Cobrado anualmente")}: R$ ${formatBrl(planAnnualTotal(plan))} (-20%)`
        : t("Cobrado mensalmente, cancele quando quiser.")}</p>
      <button class="btn ${plan.recommended ? "btn-pink" : "btn-ghost"}" data-buy-plan="${plan.id}" ${demo ? "" : "disabled"}>
        ${demo ? t("Assinar (demonstração)") : t("Assinatura em breve")}</button>
    </article>`).join("");
  const rows = PREMIUM_COMPARISON.map((row) => `<tr>
    <th scope="row">${esc(t(row.feature))}</th>
    <td>${esc(t(row.gratis))}</td><td>${esc(t(row.basico))}</td><td>${esc(t(row.completo))}</td></tr>`).join("");
  return `<h2>👑 ${t("Premium para Servidores")}</h2>
    <p class="subtitle">${demo ? `🧪 ${t("Demonstração — compra simulada, sem cobrança.")} ` : ""}${t("Recursos extras para a sua comunidade crescer com a Sophia.")}</p>
    <p class="payment-methods"><strong>${t("Nós aceitamos")}:</strong>
      ${PAYMENT_METHODS.map((m) => `<span class="subfunction-chip">${esc(t(m))}</span>`).join(" ")}</p>
    ${toggle}
    <div class="panel-grid">${cards}</div>
    <article class="card"><h3>${t("Compare os planos")}</h3>
      <div class="table-wrap"><table class="compare-table">
        <thead><tr><th scope="col">${t("Recurso")}</th><th scope="col">${t("Grátis")}</th>
        <th scope="col">${t("Básico")}</th><th scope="col">${t("Completo")}</th></tr></thead>
        <tbody>${rows}</tbody></table></div></article>
    <div class="panel-grid">
      <article class="card"><h3>🔑 ${t("Ativar chave Premium")}</h3>
        <label>${t("Chave")}</label><input type="text" id="premiumKey" placeholder="SOPHIA-XXXX-XXXX" ${demo ? "" : "disabled"}>
        <button class="btn btn-pink" id="activateKey" ${demo ? "" : "disabled"}>${t("Ativar chave")}</button>
        <p><small>${demo ? t("Demonstração: qualquer chave ativa o Completo por 30 dias, sem cobrança.")
          : t("Ativação de chaves aguarda endpoint; somente o dono gerencia o Premium.")}</small></p>
        <p id="keyStatus"></p></article>
      <article class="card"><h3>🏅 ${t("Insígnia personalizada")}</h3>
        <label>${t("Texto da insígnia")}</label><input type="text" id="badgeText" value="⭐ Premium" ${demo ? "" : "disabled"}>
        <p>${t("Prévia")}: <span class="badge-new" id="badgePreview">⭐ Premium</span></p></article>
      <article class="card"><h3>🎁 ${t("Benefícios ativos")}</h3>
        <p>💭 ${t("Multiplicador da recompensa diária")}: <strong>2×</strong> (${t("Completo")})</p>
        <p>⭐ ${t("Drops da Sophia")}: <strong>${t("ligados")}</strong></p>
        <p>🛍️ ${t("Dias sem taxas na lojinha")}: <strong>30 ${t("dias/mês")}</strong></p></article>
    </div>`;
}

function bindPremium(rerender: () => void): void {
  document.querySelectorAll<HTMLElement>("[data-billing]").forEach((btn) => {
    btn.addEventListener("click", () => {
      billingCycle = (btn.dataset.billing as BillingCycle) ?? "mensal";
      rerender();
    });
  });
  $("#activateKey")?.addEventListener("click", () => {
    const key = $<HTMLInputElement>("#premiumKey").value.trim();
    if (!key) { toast(t("Informe a chave Premium.")); return; }
    const until = new Date(Date.now() + 30 * 86400000).toLocaleDateString(currentLocale);
    const el = $("#keyStatus");
    if (el) el.innerHTML = `✅ ${t("Premium Completo ativo até")} <strong>${esc(until)}</strong> (${t("demonstração")})`;
    toast(t("Chave ativada (demonstração) 🔑"));
  });
  $("#badgeText")?.addEventListener("input", (e) => {
    const el = $("#badgePreview");
    if (el) el.textContent = (e.target as HTMLInputElement).value || "⭐ Premium";
  });
  document.querySelectorAll<HTMLElement>("[data-buy-plan]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const plan = PREMIUM_PLANS.find((p) => p.id === btn.dataset.buyPlan);
      toast(`${t("Compra de demonstração")}: ${t(plan?.label ?? "")} ${t(billingCycle)} — ${t("nenhuma cobrança foi feita")} 🧪`);
    });
  });
}

const DEMO_AUDIT: AuditRow[] = [
  { id: "a1", occurred_at: "2026-12-16 14:32", actor_name: "AutoMod", action: "moderacao.spam_removido", target: "@tech_user", module: "moderacao", details: { canal: "#geral", motivo: "Spam" } },
  { id: "a2", occurred_at: "2026-12-16 13:05", actor_name: "Sophia", action: "comunidade.painel_publicado", target: "#pegar-cargos", module: "comunidade", details: { pares: 4 } },
  { id: "a3", occurred_at: "2026-12-16 11:48", actor_name: "Rebeca", action: "config.boas_vindas", target: "#boas-vindas", module: "config", details: { campo: "welcome_title" } },
  { id: "a4", occurred_at: "2026-12-16 10:20", actor_name: "Dohko", action: "auth.sessao_revogada", target: "dispositivo", module: "auth", details: { atual: false } },
];

function auditView(rows: AuditRow[], demo: boolean): string {
  const modules = ["todos", ...new Set(rows.map((r) => r.module))];
  const filtered = filterAudit(rows, state.demo.auditQuery, state.demo.auditModule);
  return `<h2>🔭 ${t("Registro de Auditoria")}</h2>
    <p class="subtitle">${demo ? `🧪 ${t("Demonstração")} — ` : ""}${t("Quem fez o quê, onde e quando neste servidor.")}</p>
    <article class="card">
      <div class="filter-row">
        <label>${t("Buscar")}<input type="search" id="auditSearch" value="${esc(state.demo.auditQuery)}" placeholder="${esc(t("quem, ação ou alvo"))}"></label>
        <label>${t("Módulo")}<select id="auditModule">${modules.map((m) =>
          `<option value="${esc(m)}" ${m === state.demo.auditModule ? "selected" : ""}>${esc(m === "todos" ? t("Todos") : m)}</option>`).join("")}</select></label>
        <button class="btn btn-ghost" id="auditExport">⬇️ ${t("Exportar CSV")}</button>
      </div>
      <div class="table-wrap"><table class="compare-table">
        <thead><tr><th scope="col">${t("Data")}</th><th scope="col">${t("Quem")}</th>
        <th scope="col">${t("Ação")}</th><th scope="col">${t("Alvo")}</th>
        <th scope="col">${t("Módulo")}</th><th scope="col">${t("Detalhe")}</th></tr></thead>
        <tbody>${filtered.map((r) => `<tr><td>${esc(r.occurred_at)}</td><td>${esc(r.actor_name)}</td>
          <td><code>${esc(r.action)}</code></td><td>${esc(r.target)}</td><td>${esc(r.module)}</td>
          <td><details><summary>${t("Ver")}</summary><pre>${esc(JSON.stringify(r.details, null, 2))}</pre></details></td></tr>`).join("")
          || `<tr><td colspan="6">${t("Nenhum evento encontrado.")}</td></tr>`}</tbody>
      </table></div>
      <p><small>${filtered.length} ${t("evento(s)")} · ${t("somente leitura; exportar baixa apenas o que está na tela.")}</small></p>
    </article>`;
}

function bindAudit(rows: AuditRow[], rerender: () => void): void {
  $("#auditSearch")?.addEventListener("input", (e) => {
    state.demo.auditQuery = (e.target as HTMLInputElement).value;
    const pos = (e.target as HTMLInputElement).selectionStart;
    rerender();
    const input = $<HTMLInputElement>("#auditSearch");
    input.focus(); input.setSelectionRange(pos, pos);
  });
  $("#auditModule")?.addEventListener("change", (e) => {
    state.demo.auditModule = (e.target as HTMLSelectElement).value;
    rerender();
  });
  $("#auditExport")?.addEventListener("click", () => {
    const blob = new Blob([auditCsv(filterAudit(rows, state.demo.auditQuery, state.demo.auditModule))],
      { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "auditoria-sophia.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  });
}

function permissionMatrixView(): string {
  const cell = (ok: boolean) => ok ? "✅" : "—";
  return `<article class="card"><h3>🔐 ${t("Matriz perfil × funcionalidade")}</h3>
    <div class="table-wrap"><table class="compare-table">
    <thead><tr><th scope="col">${t("Funcionalidade")}</th><th scope="col">${t("Dono")}</th>
    <th scope="col">${t("Administrador")}</th><th scope="col">${t("Moderador")}</th><th scope="col">${t("Membro")}</th></tr></thead>
    <tbody>${PERMISSION_MATRIX.map((r) => `<tr><th scope="row">${esc(t(r.feature))}</th>
      <td>${cell(r.dono)}</td><td>${cell(r.admin)}</td><td>${cell(r.moderador)}</td><td>${cell(r.membro)}</td></tr>`).join("")}</tbody>
    </table></div>
    <p><small>${t("Leitura da matriz; a escrita segue o RBAC do servidor por guild_id (401/403 = somente leitura).")}</small></p></article>`;
}

/* ----- Cargos por reação: prévia, simulação e formulário de pares ----- */

function reactionPreviewHtml(
  title: string, description: string, mode: string,
  pairs: ReactionRoleDraftPair[], selected: string[], panelKey: string,
): string {
  return `<div class="embed"><span class="tag">Sophia · BOT</span>
    <h3>${esc(title || t("Escolha seu cargo!"))}</h3>
    <p>${esc(description || (mode === "unique"
      ? t("Reaja para receber um cargo. Você pode escolher apenas 1 cargo por vez.")
      : t("Reaja para receber ou remover um cargo.")))}</p>
    <div class="role-btns">${pairs.filter((p) => p.emoji && p.roleId).map((p) =>
      `<button type="button" data-reaction-sim="${esc(panelKey)}"
        data-reaction-role="${esc(p.roleId)}" data-reaction-emoji="${esc(p.emoji)}"
        data-reaction-mode="${esc(mode)}"
        aria-pressed="${selected.includes(p.roleId)}"
        style="background:${selected.includes(p.roleId) ? "#16a34a" : "#8b32ff"}">
        ${esc(p.emoji)} ${esc(p.label || p.roleId)}${selected.includes(p.roleId) ? " ✅" : ""}
      </button>`).join("") || `<p>${t("Adicione pares emoji → cargo para ver a prévia.")}</p>`}</div>
    <p role="status" data-reaction-sim-result="${esc(panelKey)}">${selected.length
      ? `${t("Simulação: você está com")} ${selected.map((r) =>
        esc(pairs.find((p) => p.roleId === r)?.label || r)).join(", ")}.`
      : t("Simulação: clique numa reação para testar como membro.")}</p></div>`;
}

function reactionPairRowHtml(
  pair: ReactionRoleDraftPair, index: number, roleOptions: string,
): string {
  return `<div class="row row-soft" data-reaction-pair="${index}">
    <label>${t("Emoji")} <input type="text" data-pair-emoji value="${esc(pair.emoji)}"
      placeholder="🎮" aria-label="${esc(t("Emoji"))} ${index + 1}"></label>
    <label>${t("Cargo")} <select class="inline" data-pair-role
      aria-label="${esc(t("Cargo"))} ${index + 1}">${roleOptions}</select></label>
    <label>${t("Rótulo")} <input type="text" data-pair-label value="${esc(pair.label)}"
      placeholder="${esc(t("Nome exibido"))}" aria-label="${esc(t("Rótulo"))} ${index + 1}"></label>
    <button type="button" class="btn btn-ghost" data-pair-remove="${index}"
      aria-label="${esc(t("Remover par"))} ${index + 1}">🗑️</button>
  </div>`;
}

function readReactionDraft(form: ParentNode): ReactionRoleDraft {
  const value = (selector: string): string =>
    form.querySelector<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>(selector)?.value ?? "";
  const pairs = [...form.querySelectorAll<HTMLElement>("[data-reaction-pair]")].map((row) => ({
    emoji: row.querySelector<HTMLInputElement>("[data-pair-emoji]")?.value.trim() ?? "",
    roleId: row.querySelector<HTMLSelectElement>("[data-pair-role]")?.value ?? "",
    label: row.querySelector<HTMLInputElement>("[data-pair-label]")?.value.trim() ?? "",
  }));
  return {
    title: value("#reactionTitle").trim(),
    description: value("#reactionDescription").trim(),
    channelId: value("#reactionChannel"),
    mode: value("#reactionMode") || "unique",
    pairs,
  };
}

function bindReactionSimulation(
  pairsByPanel: Map<string, ReactionRoleDraftPair[]>,
  rerender: () => void,
): void {
  document.querySelectorAll<HTMLButtonElement>("[data-reaction-sim]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const panelKey = btn.dataset.reactionSim ?? "";
      const pairs = pairsByPanel.get(panelKey) ?? [];
      const pair = pairs.find((p) => p.roleId === btn.dataset.reactionRole);
      if (!pair) return;
      const result = simulateReactionRole(
        state.demo.reactionSimulated[panelKey] ?? [], pair,
        btn.dataset.reactionMode ?? "unique", pairs);
      state.demo.reactionSimulated[panelKey] = result.roleIds;
      const label = (roleId: string): string =>
        pairs.find((p) => p.roleId === roleId)?.label || roleId;
      toast(result.added.length
        ? `${t("Cargo recebido (simulação)")}: ${result.added.map(label).join(", ")} ✅`
        : `${t("Cargo removido (simulação)")}: ${result.removed.map(label).join(", ")}`);
      rerender();
    });
  });
}

let reactionEditingId: string | null = null;
let reactionDraft: ReactionRoleDraft = {
  title: "", description: "", channelId: "", mode: "unique",
  pairs: [{ emoji: "🎮", roleId: "", label: "" }],
};
let reactionChannels: Array<{ id: string; name: string }> = [];
let reactionRoles: Array<{ id: string; name: string }> = [];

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
      const onOff = (key: string, v: boolean, label: string) => `<label class="switch"><input type="checkbox" data-config-toggle="${key}" ${v ? "checked" : ""} ${state.readOnly ? "disabled" : ""} aria-label="${esc(t(label))}"><span></span></label>`;
      const onOffDisabled = (label: string) => `<label class="switch"><input type="checkbox" disabled aria-label="${esc(t(label))}"><span></span></label>`;
      return `<div class="overview-head"><div><h2>${t("Visão geral")}</h2>
        <p class="subtitle">${t("Resumo do servidor")} ${esc(d.guild.name)} ${t("e atalhos para os módulos mais usados.")}</p></div>
        <button class="btn btn-save" data-overview-save>${t("Salvar alterações")}</button></div>
        <div class="overview-stats">
          <article><strong>${d.reaction_role_panels_total}</strong><span>${t("Painéis de cargos por reação")}</span><small>${t("Dados reais do servidor")}</small></article>
          <article><strong>${d.button_role_bindings_total}</strong><span>${t("Botões de cargo")}</span><small>${esc(d.config.prefix)}</small></article>
          <article><strong>—</strong><span>${t("Mensagens (7 dias)")}</span><small>${t("Sem dados do back-end ainda")}</small></article>
          <article><strong>—</strong><span>${t("Notícias publicadas")}</span><small>Jornal MAB</small></article>
        </div>
        <section class="overview-modules"><h3>${t("Módulos ativos")}</h3><p>${t("Ligue ou desligue sem sair desta tela.")}</p>
          <div><span><strong>${t("Boas-vindas")}</strong><small>${t("Mensagem automática para quem entra")}</small></span>${onOff("welcome_enabled", d.config.welcome_enabled, "Boas-vindas")}</div>
          <div><span><strong>${t("Moderação automática")}</strong><small>${t("Anti-spam e filtro de links")}</small></span>${onOffDisabled("Moderação automática")}</div>
          <div><span><strong>${t("Cargos por reação")}</strong><small>${t("Painéis reais deste servidor")}</small></span>${onOff("reaction_roles_enabled", d.config.reaction_roles_enabled, "Cargos por reação")}</div>
          <div><span><strong>${t("Níveis e cargos")}</strong><small>${t("XP por mensagem e recompensas")}</small></span>${onOffDisabled("Níveis e cargos")}</div>
        </section>`;
    }
    case "comunidade": {
      const d = data as ComunidadeData;
      const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
      const canManage = guild ? guildAccess(guild).canManage : false;
      const writeEnabled = canManage && !state.readOnly;
      const roleOptions = (selected: string): string =>
        `<option value="">${t("Escolha o cargo")}</option>` + reactionRoles
          .map((r) => `<option value="${esc(r.id)}" ${r.id === selected ? "selected" : ""}>${esc(r.name)}</option>`).join("");
      const panels = d.reaction_role_panels.length
        ? d.reaction_role_panels.map((panel) => {
            const pairs = panel.pairs.map((pair) => ({
              emoji: pair.emoji, roleId: pair.role_id, label: pair.label,
            }));
            return `<article class="card"><h3>${esc(panel.title)}</h3>
              <p><small>${t("Modo")} ${esc(panel.mode)} · ${panel.pairs.length} ${t("par(es)")} · ${panel.message_id ? t("publicado") : t("não publicado")}</small></p>
              ${reactionPreviewHtml(panel.title, panel.description, panel.mode, pairs,
                state.demo.reactionSimulated[panel.id] ?? [], panel.id)}
              <p>
                <button class="btn btn-ghost" data-edit-panel="${esc(panel.id)}" ${writeEnabled ? "" : "disabled"}>${t("Editar")}</button>
                <button class="btn btn-pink" data-publish-panel="${esc(panel.id)}" ${writeEnabled ? "" : "disabled"}>${t("Publicar")}</button>
                <button class="btn btn-ghost" data-delete-panel="${esc(panel.id)}" ${writeEnabled ? "" : "disabled"}>${t("Excluir")}</button>
              </p>
            </article>`;
          }).join("")
        : `<article class="card"><p>${t("Nenhum painel de cargos por reação ainda. Crie o primeiro no formulário.")}</p></article>`;
      return `<h2>${t("Comunidade · Cargos por reação")}</h2>
        <p class="subtitle">${t("Painéis reais deste servidor. No modo unique, escolher um cargo remove os outros do painel.")}</p>
        ${writeEnabled ? "" : `<p><small>🔒 ${esc(t(canManage ? "Somente leitura" : "Sem permissão de gestão neste servidor"))}</small></p>`}
        <div class="panel-grid">
          <div>${panels}
            <article class="card">
            ${switchRow("reaction_roles_enabled", "Cargos por reação", "Liga/desliga os painéis neste servidor.", d.reaction_roles_enabled)}
            ${switchRow("button_roles_enabled", "Botões de cargo", "Liga/desliga os botões de cargo.", d.button_roles_enabled)}
            </article>
          </div>
          <article class="card" id="reactionForm"><h3>${reactionEditingId ? t("Editar painel") : t("Novo painel")}</h3>
            <label for="reactionTitle">${t("Título")}</label>
            <input type="text" id="reactionTitle" value="${esc(reactionDraft.title)}" placeholder="Ex.: Escolha seu cargo!">
            <label for="reactionDescription">${t("Descrição")}</label>
            <textarea id="reactionDescription" rows="2">${esc(reactionDraft.description)}</textarea>
            <label for="reactionChannel">${t("Canal de publicação")}</label>
            <select class="inline" id="reactionChannel">
              <option value="">${t("Escolha o canal")}</option>
              ${reactionChannels.map((c) => `<option value="${esc(c.id)}" ${c.id === reactionDraft.channelId ? "selected" : ""}>#${esc(c.name)}</option>`).join("")}
            </select>
            <label for="reactionMode">${t("Modo")}</label>
            <select class="inline" id="reactionMode">
              ${["unique", "normal", "binding", "verify", "drop", "reversed"].map((mode) =>
                `<option value="${mode}" ${mode === reactionDraft.mode ? "selected" : ""}>${mode}${mode === "unique" ? ` — ${t("escolha exclusiva")}` : ""}</option>`).join("")}
            </select>
            <h4>${t("Pares emoji → cargo")}</h4>
            <div id="reactionPairs">${reactionDraft.pairs.map((pair, i) =>
              reactionPairRowHtml(pair, i, roleOptions(pair.roleId))).join("")}</div>
            <button type="button" class="btn btn-ghost" id="addReactionPair" ${writeEnabled ? "" : "disabled"}>${t("Adicionar par")}</button>
            <h4>${t("Prévia e simulação")}</h4>
            <div id="reactionDraftPreview">${reactionPreviewHtml(
              reactionDraft.title, reactionDraft.description, reactionDraft.mode,
              reactionDraft.pairs, state.demo.reactionSimulated["rascunho"] ?? [], "rascunho")}</div>
            <p role="status" id="reactionFormStatus"></p>
            <button class="btn btn-pink" id="saveReactionPanel" ${writeEnabled ? "" : "disabled"}>
              ${reactionEditingId ? t("Salvar alterações") : t("Criar painel")}</button>
            ${reactionEditingId ? `<button class="btn btn-ghost" id="cancelReactionEdit">${t("Cancelar edição")}</button>` : ""}
          </article>
        </div>`;
    }
    case "seguranca": {
      const d = data as SegurancaData;
      return `<h2>${t("Segurança")}</h2><p class="subtitle">${t("Quem pode administrar este servidor no painel.")}</p>
        <article class="card">
          <p>🔒 ${t("Acesso:")} <strong>${t("dono, Administrador ou Gerenciar servidor")}</strong>, ${t("com a Sophia presente")} (${t(d.sophia_present ? "sim" : "não")}).</p>
          <p>🛡️ ${t("Escritas exigem CSRF da sessão:")} <strong>${t(d.csrf_required_for_writes ? "sim" : "não")}</strong>. ${t("Sem sessão ou sem permissão, o painel fica somente leitura.")}</p>
          <p>${t("Sessão persistente rolante de 7 dias no servidor; tokens do Discord nunca vão para o navegador.")}</p>
        </article>` + permissionMatrixView();
    }
    case "engajamento": {
      const d = data as EngajamentoData;
      const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
      const access = joinLeaveAccess({
        demo: false,
        canManage: guild ? guildAccess(guild).canManage : false,
        readOnly: state.readOnly,
      });
      const color = `#${Math.max(0, Math.min(0xffffff, d.welcome_color || 0x8b32ff)).toString(16).padStart(6, "0")}`;
      const farewellColor = `#${Math.max(0, Math.min(0xffffff, d.farewell_color || 0x8b32ff)).toString(16).padStart(6, "0")}`;
      const config: JoinLeaveConfig = {
        joinEnabled: d.welcome_enabled,
        joinChannel: d.welcome_channel_id === null ? "" : String(d.welcome_channel_id),
        deleteAfterSeconds: 0,
        leaveEnabled: d.farewell_enabled,
        leaveChannel: d.farewell_channel_id === null ? "" : String(d.farewell_channel_id),
        dmEnabled: false,
        messages: {
          entrada: {
            mode: "basico", content: "",
            embeds: [{ ...emptyEmbed(), color, title: d.welcome_title,
              description: d.welcome_description, imageUrl: d.welcome_image_url }],
            buttonRows: [],
          },
          saida: {
            mode: "basico", content: "",
            embeds: [{ ...emptyEmbed(), color: farewellColor, title: d.farewell_title,
              description: d.farewell_description, imageUrl: d.farewell_image_url }],
            buttonRows: [],
          },
          dm: defaultJoinLeaveConfig().messages.dm,
        },
      };
      return joinLeaveView(config, { demo: false, enabled: access.enabled, reason: access.reason });
    }
    case "registros": {
      const d = data as RegistrosData;
      const rows: AuditRow[] = d.events.map((e) => ({
        id: e.id, occurred_at: e.occurred_at.slice(0, 16).replace("T", " "),
        actor_name: e.actor_name, action: e.action,
        target: String(e.details?.target ?? e.details?.channel ?? e.guild_id ?? "—"),
        module: auditModuleOf(e.action), details: e.details ?? {},
      }));
      lastAuditRows = rows;
      return auditView(rows, false);
    }
    case "conta": {
      const d = data as ContaData;
      const user = d.user ?? state.bootstrap?.user;
      const expires = state.bootstrap?.session.expires_at;
      return `<h2>${t("Conta")}</h2><p class="subtitle">${t("Perfil conectado via SSO do Discord.")}</p>
        <article class="card"><h3 class="identity-row">${avatarHtml(userIdentity(user, false), "identity-avatar")} ${esc(user?.display_name ?? t("Usuário"))}</h3>
        <p>@${esc(user?.username ?? "")} · ${t("Servidor atual:")} <strong>${esc(d.guild_name)}</strong></p>
        ${expires ? `<p>${t("Sessão rolante válida até")} ${esc(expires.slice(0, 16).replace("T", " "))} ${t("(renova a cada uso).")}</p>` : ""}
        <button class="btn btn-ghost" id="logoutFromConta">${t("Sair")}</button></article>`;
    }
    case "plano":
      return premiumView(false)
        + `<article class="card"><p>${t("Este servidor ainda não tem assinatura ativa.")}</p></article>`;
    case "moderacao":
    case "suporte":
    case "conteudo":
    case "voz":
      return pendingModuleView(moduleId, label, envelope.reason);
    default:
      return emptyState(label, envelope.reason);
  }
}

/** UI completa pronta para a API; sem endpoint, somente leitura honesto. */
function pendingModuleView(moduleId: ModuleId, label: string, reason?: string): string {
  const banner = `<p class="subtitle">🚧 ${esc(t(reason ?? "Módulo aguardando back-end por guild_id."))}</p>
    <article class="card"><p><strong>${t("Somente leitura:")}</strong> ${t("a tela está pronta e os controles abaixo ficam desabilitados até o endpoint existir — nenhum dado fictício é exibido como real.")}</p></article>`;
  const dis = "disabled";
  switch (moduleId) {
    case "moderacao":
      return `<h2>${t("Moderação")}</h2>${banner}<div class="panel-grid">
        <article class="card"><h3>${t("Filtros")}</h3>
          ${switchRow("antispam", t("Filtro antispam"), t("Flood e mensagens repetidas."), false, true)}
          ${switchRow("links", t("Bloquear links suspeitos"), t("Fora da lista permitida."), false, true)}
          <label>${t("Palavras bloqueadas (uma por linha)")}</label>
          <textarea rows="3" ${dis} placeholder="termo1&#10;termo2"></textarea>
          <label>${t("Silêncio padrão (minutos)")}</label><input type="text" ${dis} placeholder="10">
          <button class="btn btn-pink" ${dis}>${t("Salvar moderação")}</button></article>
        <article class="card"><h3>${t("Painéis de moderação")}</h3>
          ${MODERATION_PANELS.map((panel) => `<div class="row row-soft"><span>${panel.icon} ${esc(t(panel.label))}<small>${t("aguardando endpoint")}</small></span></div>`).join("")}
          <p>${t("Nenhuma ação real a exibir ainda. Com o endpoint, punições e automod aparecem aqui e em Registro de Auditoria.")}</p></article></div>`;
    case "suporte":
      return `<h2>${t("Suporte")}</h2>${banner}<div class="panel-grid">
        <article class="card"><h3>${t("Tickets")}</h3><p>${t("Nenhum ticket real a exibir ainda.")}</p>
          <label>${t("Categoria")}</label><select class="inline" ${dis}>
          <option>${t("Dúvida")}</option><option>${t("Problema técnico")}</option><option>${t("Plano Premium")}</option></select>
          <label>${t("Prioridade")}</label><select class="inline" ${dis}>
          <option>${t("Normal")}</option><option>${t("Alta")}</option><option>${t("Urgente")}</option></select></article>
        <article class="card"><h3>${t("Abrir ticket")}</h3>
          <label>${t("Assunto")}</label><input type="text" ${dis} placeholder="${esc(t("Descreva o problema"))}">
          <label>${t("Detalhes")}</label><textarea rows="3" ${dis}></textarea>
          <button class="btn btn-pink" ${dis}>${t("Abrir ticket")}</button></article></div>`;
    case "conteudo":
      return `<h2>${t("Conteúdo")}</h2>${banner}<div class="panel-grid">
        <article class="card"><h3>${t("Nova mensagem programada")}</h3>
          <label>${t("Título")}</label><input type="text" ${dis} placeholder="${esc(t("Ex.: Live hoje às 20h!"))}">
          <label>${t("Texto")}</label><textarea rows="4" ${dis}></textarea>
          <label>${t("Canal")}</label><select class="inline" ${dis}><option>#anuncios</option></select>
          <label>${t("Data e hora")}</label><input type="text" ${dis} placeholder="2027-01-10 20:00">
          <button class="btn btn-pink" ${dis}>${t("Programar envio")}</button></article>
        <article class="card"><h3>${t("Prévia")}</h3><div class="embed"><span class="tag">Sophia · BOT</span>
          <h3>${t("Seu título aqui")}</h3><p>${t("O anúncio aparece nesta prévia.")}</p></div></article></div>`;
    case "voz":
      return `<h2>${t("Voz")}</h2>${banner}<div class="panel-grid">
        <article class="card"><h3>${t("Salas temporárias")}</h3>
          ${switchRow("temp_voice", t("Criar sala ao entrar"), t("Sala própria que some ao esvaziar."), false, true)}
          <label>${t("Limite padrão de membros")}</label><input type="text" ${dis} placeholder="${esc(t("0 = sem limite"))}">
          <button class="btn btn-pink" ${dis}>${t("Salvar voz")}</button></article>
        <article class="card"><h3>${t("Estatísticas de voz")}</h3>
          <p>${t("Sem dados reais ainda; tempo em voz e salas ativas virão do endpoint.")}</p></article></div>`;
    default:
      return emptyState(label, reason);
  }
}

function switchRow(key: string, label: string, desc: string, checked: boolean, disabled = false): string {
  return `<div class="row row-soft"><span>${esc(t(label))}<small>${esc(t(desc))}</small></span>
    <label class="switch"><input type="checkbox" data-config-toggle="${esc(key)}" ${checked ? "checked" : ""} ${state.readOnly || disabled ? "disabled" : ""}><span></span></label></div>`;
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
    const data = envelope.data as ComunidadeData | null;
    const pairsByPanel = new Map<string, ReactionRoleDraftPair[]>();
    for (const panel of data?.reaction_role_panels ?? []) {
      pairsByPanel.set(panel.id, panel.pairs.map((pair) => ({
        emoji: pair.emoji, roleId: pair.role_id, label: pair.label,
      })));
    }
    pairsByPanel.set("rascunho", reactionDraft.pairs);
    bindReactionSimulation(pairsByPanel, () => void openModule("comunidade"));

    const form = document.querySelector<HTMLElement>("#reactionForm");
    const syncDraft = (): ReactionRoleDraft => {
      if (form) reactionDraft = readReactionDraft(form);
      return reactionDraft;
    };
    form?.addEventListener("input", () => {
      const draft = syncDraft();
      const preview = document.querySelector("#reactionDraftPreview");
      if (preview) {
        preview.innerHTML = reactionPreviewHtml(
          draft.title, draft.description, draft.mode, draft.pairs,
          state.demo.reactionSimulated["rascunho"] ?? [], "rascunho");
        pairsByPanel.set("rascunho", draft.pairs);
        bindReactionSimulation(pairsByPanel, () => void openModule("comunidade"));
      }
    });
    document.querySelector("#addReactionPair")?.addEventListener("click", () => {
      syncDraft();
      reactionDraft.pairs.push({ emoji: "", roleId: "", label: "" });
      void openModule("comunidade");
    });
    document.querySelectorAll<HTMLButtonElement>("[data-pair-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        syncDraft();
        reactionDraft.pairs.splice(Number(btn.dataset.pairRemove), 1);
        if (!reactionDraft.pairs.length) {
          reactionDraft.pairs.push({ emoji: "", roleId: "", label: "" });
        }
        void openModule("comunidade");
      });
    });
    document.querySelectorAll<HTMLButtonElement>("[data-edit-panel]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const panel = data?.reaction_role_panels.find((x) => x.id === btn.dataset.editPanel);
        if (!panel) return;
        reactionEditingId = panel.id;
        reactionDraft = {
          title: panel.title, description: panel.description,
          channelId: panel.channel_id, mode: panel.mode,
          pairs: panel.pairs.map((pair) => ({
            emoji: pair.emoji, roleId: pair.role_id, label: pair.label,
          })),
        };
        void openModule("comunidade");
      });
    });
    document.querySelector("#cancelReactionEdit")?.addEventListener("click", () => {
      reactionEditingId = null;
      reactionDraft = { title: "", description: "", channelId: "", mode: "unique",
        pairs: [{ emoji: "🎮", roleId: "", label: "" }] };
      void openModule("comunidade");
    });
    document.querySelectorAll<HTMLButtonElement>("[data-publish-panel]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api.publishReactionRolePanel(guildId, btn.dataset.publishPanel ?? "");
          toast(t("Painel publicado no Discord 🎉"));
          await openModule("comunidade");
        } catch (error) {
          handleApiError(error, "Não foi possível publicar o painel.");
        }
      });
    });
    document.querySelectorAll<HTMLButtonElement>("[data-delete-panel]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!window.confirm(t("Excluir este painel de cargos por reação?"))) return;
        try {
          await api.deleteReactionRolePanel(guildId, btn.dataset.deletePanel ?? "");
          toast(t("Painel excluído ✅"));
          await openModule("comunidade");
        } catch (error) {
          handleApiError(error, "Não foi possível excluir o painel.");
        }
      });
    });
    void (async () => {
      try {
        const [{ channels }, { roles }] = await Promise.all([
          api.channels(guildId),
          api.roles(guildId),
        ]);
        const nextChannels = channels.map((c) => ({ id: c.id, name: c.name }));
        const nextRoles = roles.filter((r) => !r.managed)
          .map((r) => ({ id: r.id, name: r.name }));
        const changed = JSON.stringify([nextChannels, nextRoles])
          !== JSON.stringify([reactionChannels, reactionRoles]);
        reactionChannels = nextChannels;
        reactionRoles = nextRoles;
        if (changed && form) {
          syncDraft();
          await openModule("comunidade");
        }
      } catch (error) {
        const status = document.querySelector("#reactionFormStatus");
        if (status) {
          status.textContent = t("Não foi possível listar canais/cargos deste servidor; confira se a Sophia está presente e tente de novo.");
        }
        handleApiError(error, "Não foi possível listar canais/cargos.");
      }
    })();
    document.querySelector("#saveReactionPanel")?.addEventListener("click", async () => {
      const draft = syncDraft();
      const errors = validateReactionRoleDraft(draft);
      const status = document.querySelector("#reactionFormStatus");
      if (errors.length) {
        if (status) status.textContent = errors.join(" ");
        toast(errors[0]);
        return;
      }
      const payload = {
        channel_id: draft.channelId, title: draft.title,
        description: draft.description, mode: draft.mode as ReactionRoleMode,
        pairs: draft.pairs.map((pair) => ({
          emoji: pair.emoji, role_id: pair.roleId,
          label: pair.label || reactionRoles.find((r) => r.id === pair.roleId)?.name || pair.roleId,
        })),
      };
      try {
        if (reactionEditingId) {
          await api.updateReactionRolePanel(guildId, reactionEditingId, payload);
          toast(t("Painel atualizado ✅ Publique para atualizar no Discord."));
        } else {
          await api.createReactionRolePanel(guildId, payload);
          toast(t("Painel criado ✅ Publique para aparecer no Discord."));
        }
        reactionEditingId = null;
        reactionDraft = { title: "", description: "", channelId: "", mode: "unique",
          pairs: [{ emoji: "🎮", roleId: "", label: "" }] };
        await openModule("comunidade");
      } catch (error) {
        handleApiError(error, "Não foi possível salvar o painel.");
      }
    });
  }

  if (moduleId === "engajamento") {
    const d = envelope.data as EngajamentoData | null;
    const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
    const access = joinLeaveAccess({
      demo: false,
      canManage: guild ? guildAccess(guild).canManage : false,
      readOnly: state.readOnly,
    });
    const config: JoinLeaveConfig = {
      joinEnabled: d?.welcome_enabled ?? false,
      joinChannel: d?.welcome_channel_id === null || d?.welcome_channel_id === undefined
        ? "" : String(d.welcome_channel_id),
      deleteAfterSeconds: 0,
      leaveEnabled: d?.farewell_enabled ?? false,
      leaveChannel: d?.farewell_channel_id === null || d?.farewell_channel_id === undefined
        ? "" : String(d.farewell_channel_id),
      dmEnabled: false,
      messages: {
        entrada: { mode: "basico", content: "", buttonRows: [],
          embeds: [{ ...emptyEmbed({
              color: `#${Math.max(0, Math.min(0xffffff, d?.welcome_color || 0x8b32ff)).toString(16).padStart(6, "0")}`,
            }), title: d?.welcome_title ?? "",
            description: d?.welcome_description ?? "", imageUrl: d?.welcome_image_url ?? "" }] },
        saida: { mode: "basico", content: "", buttonRows: [],
          embeds: [{ ...emptyEmbed({
              color: `#${Math.max(0, Math.min(0xffffff, d?.farewell_color || 0x8b32ff)).toString(16).padStart(6, "0")}`,
            }), title: d?.farewell_title ?? "",
            description: d?.farewell_description ?? "", imageUrl: d?.farewell_image_url ?? "" }] },
        dm: defaultJoinLeaveConfig().messages.dm,
      },
    };
    // Canais reais do servidor (contrato existente), sem inventar rota.
    void (async () => {
      try {
        const { channels } = await api.channels(guildId);
        for (const [id, current] of [["jlJoinChannel", config.joinChannel],
          ["jlLeaveChannel", config.leaveChannel]] as const) {
          const select = document.querySelector<HTMLSelectElement>(`#${id}`);
          if (!select) continue;
          select.innerHTML = `<option value="">${t("Não postar")}</option>` + channels
            .map((c) => `<option value="${esc(c.id)}" ${String(c.id) === current ? "selected" : ""}># · ${esc(c.name)}</option>`)
            .join("");
        }
      } catch (error) {
        handleApiError(error, "Não foi possível listar canais/cargos.");
      }
    })();
    const persist = async (cfg: JoinLeaveConfig): Promise<void> => {
      const join = cfg.messages.entrada.embeds[0];
      const leave = cfg.messages.saida.embeds[0];
      await api.updateConfig(guildId, {
        welcome_enabled: cfg.joinEnabled,
        welcome_channel_id: cfg.joinChannel === "" ? null : cfg.joinChannel,
        welcome_title: join?.title ?? "",
        welcome_description: cfg.messages.entrada.content || (join?.description ?? ""),
        welcome_color: join?.color ?? "#8b32ff",
        welcome_image_url: join?.imageUrl ?? "",
        farewell_enabled: cfg.leaveEnabled,
        farewell_channel_id: cfg.leaveChannel === "" ? null : cfg.leaveChannel,
        farewell_title: leave?.title ?? "",
        farewell_description: cfg.messages.saida.content || (leave?.description ?? ""),
        farewell_color: leave?.color ?? "#8b32ff",
        farewell_image_url: leave?.imageUrl ?? "",
      });
    };
    bindJoinLeave(config, {
      demo: false, enabled: access.enabled, reason: access.reason,
      onSaveConfig: async (cfg) => {
        try {
          await persist(cfg);
          toast(t("Mensagens de Entrada/Saída salvas ✅"));
          await openModule("engajamento");
        } catch (error) {
          handleApiError(error, "Não foi possível salvar as boas-vindas.");
        }
      },
      onSaveMessage: async (kind) => {
        if (kind === "dm") {
          toast(t(JOIN_LEAVE_PENDING_REASON));
          return;
        }
        try {
          await persist(config);
          toast(t("Mensagem salva ✅"));
          await openModule("engajamento");
        } catch (error) {
          handleApiError(error, "Não foi possível salvar as boas-vindas.");
        }
      },
    });
  }

  if (moduleId === "visao-geral") {
    document.querySelector("[data-overview-save]")?.addEventListener("click", async () => {
      toast(t("Alterações salvas ✅"));
      await openModule("visao-geral");
    });
  }
  if (moduleId === "registros") bindAudit(lastAuditRows, () => void openModule("registros"));
  if (moduleId === "conta") {
    $("#logoutFromConta").addEventListener("click", () => void logout());
  }
  if (moduleId === "plano") bindPremium(() => void openModule("plano"));
  void envelope;
}

/* ---------------- Mensagens de Entrada/Saída + Editor de Mensagem ---------------- */

const JL_KIND_LABELS: Record<JoinLeaveKind, string> = {
  entrada: "Mensagem quando alguém entrar",
  saida: "Mensagem quando alguém sair",
  dm: "Mensagem direta de boas-vindas",
};
const DEMO_CHANNELS = ["#entrada", "#boas-vindas", "#geral", "#anuncios"];

function placeholderContext(): PlaceholderContext {
  const identity = currentIdentity();
  const guild = state.guilds.find((g) => g.id === state.selectedGuildId);
  return {
    userMention: state.mode === "demo" ? "@novo-membro" : `@${identity.username || identity.displayName}`,
    userName: state.mode === "demo" ? "novo-membro" : identity.displayName,
    userAvatar: identity.avatarUrl ?? "",
    userId: state.bootstrap?.user?.id ?? "123456789012345678",
    userDiscriminator: "0000",
    userTag: identity.handle || "@membro",
    guildName: selectedGuildName(),
    guildSize: state.mode === "demo" ? "226" : "—",
    guildIcon: guild?.icon_url ?? "",
  };
}

function safeImageUrl(url: string, ctx: PlaceholderContext): string {
  const rendered = renderPlaceholders(url, ctx);
  return /^https?:\/\/\S+$/.test(rendered) ? rendered : "";
}

function messagePreviewHtml(message: JoinLeaveMessage, ctx: PlaceholderContext): string {
  const content = renderPlaceholders(message.content, ctx);
  const embeds = message.embeds.map((embed) => {
    const thumb = safeImageUrl(embed.thumbnailUrl, ctx);
    const image = safeImageUrl(embed.imageUrl, ctx);
    const authorIcon = safeImageUrl(embed.authorIconUrl, ctx);
    const footerIcon = safeImageUrl(embed.footerIconUrl, ctx);
    return `<div class="msg-embed" style="border-left-color:${esc(embed.color)}">
      ${embed.authorName ? `<p class="msg-embed-author">${authorIcon ? `<img src="${esc(authorIcon)}" alt="" referrerpolicy="no-referrer">` : ""}${esc(renderPlaceholders(embed.authorName, ctx))}</p>` : ""}
      ${embed.title ? `<h4>${esc(renderPlaceholders(embed.title, ctx))}</h4>` : ""}
      ${embed.description ? `<p>${esc(renderPlaceholders(embed.description, ctx))}</p>` : ""}
      ${embed.fields.length ? `<div class="msg-fields">${embed.fields.map((field) =>
        `<div class="${field.inline ? "msg-field-inline" : ""}"><strong>${esc(renderPlaceholders(field.name, ctx))}</strong><span>${esc(renderPlaceholders(field.value, ctx))}</span></div>`).join("")}</div>` : ""}
      ${thumb ? `<img class="msg-thumb" src="${esc(thumb)}" alt="${esc(t("Thumbnail do embed"))}" referrerpolicy="no-referrer">` : ""}
      ${image ? `<img class="msg-image" src="${esc(image)}" alt="${esc(t("Imagem do embed"))}" referrerpolicy="no-referrer">` : ""}
      ${embed.footerText ? `<p class="msg-footer">${footerIcon ? `<img src="${esc(footerIcon)}" alt="" referrerpolicy="no-referrer">` : ""}${esc(renderPlaceholders(embed.footerText, ctx))}</p>` : ""}
    </div>`;
  }).join("");
  const buttons = message.buttonRows.map((row) => `<div class="msg-buttons">${row.map((button) =>
    /^https?:\/\/\S+$/.test(button.url)
      ? `<a class="btn btn-ghost" href="${esc(button.url)}" target="_blank" rel="noopener noreferrer">${esc(button.emoji)} ${esc(renderPlaceholders(button.label, ctx))}</a>`
      : `<button type="button" class="btn btn-ghost" disabled>${esc(button.emoji)} ${esc(renderPlaceholders(button.label, ctx))}</button>`,
  ).join("")}</div>`).join("");
  return `<div class="embed msg-preview"><span class="tag">Sophia · APP</span>
    ${content ? `<p>${esc(content)}</p>` : ""}
    ${embeds}${buttons}
    ${!content && !embeds ? `<p><small>${t("Mensagem vazia.")}</small></p>` : ""}
  </div>`;
}

interface JoinLeaveViewOptions {
  demo: boolean;
  enabled: boolean;
  reason: string | null;
}

function jlSwitch(id: string, label: string, desc: string, checked: boolean,
  disabled: boolean, reason?: string): string {
  return `<div class="row row-soft"><span>${esc(t(label))}<small>${esc(t(desc))}${reason ? ` 🔒 ${esc(t(reason))}` : ""}</small></span>
    <label class="switch"><input type="checkbox" id="${id}" ${checked ? "checked" : ""}
      ${disabled ? "disabled" : ""} aria-label="${esc(t(label))}"><span></span></label></div>`;
}

function joinLeaveView(config: JoinLeaveConfig, opts: JoinLeaveViewOptions): string {
  const dis = opts.enabled ? "" : "disabled";
  const pending = opts.demo ? "" : JOIN_LEAVE_PENDING_REASON;
  const channelOptions = (current: string): string => opts.demo
    ? DEMO_CHANNELS.map((ch) => `<option value="${esc(ch)}" ${ch === current ? "selected" : ""}># · ${esc(ch.slice(1))}</option>`).join("")
    : `<option value="" ${current === "" ? "selected" : ""}>${t("Não postar")}</option>
       ${current ? `<option value="${esc(current)}" selected>${esc(current)}</option>` : ""}`;
  const ctx = placeholderContext();
  const messageCard = (kind: JoinLeaveKind): string => `
    <div class="jl-message-head"><h4>${esc(t(JL_KIND_LABELS[kind]))}</h4>
      <button type="button" class="btn btn-pink" data-jl-edit="${kind}" ${dis}>${t("Editar")}</button></div>
    ${messagePreviewHtml(config.messages[kind], ctx)}`;
  return `<h2>👋 ${t("Mensagens de Entrada/Saída")}</h2>
    <p class="subtitle">${t("Anuncie quem está entrando e saindo do seu servidor da maneira que você quiser! Envie mensagens para novatos via mensagem direta com informações sobre o seu servidor para não encher o chat com informações repetidas e muito mais!")}</p>
    ${opts.demo ? `<p class="subtitle">🧪 ${t("Demonstração — dados de exemplo, sem acesso real ao Discord.")}</p>` : ""}
    ${opts.enabled ? "" : `<article class="card"><p>🔒 ${esc(t(opts.reason ?? "Somente leitura"))}</p></article>`}
    <article class="card">
      ${jlSwitch("jlJoinEnabled", "Ativar as mensagens quando alguém entrar",
        "Publica a mensagem de boas-vindas no canal escolhido.", config.joinEnabled, !opts.enabled)}
      <label for="jlJoinChannel">${t("Canal onde serão enviadas as mensagens")}</label>
      <select class="inline" id="jlJoinChannel" ${dis}>${channelOptions(config.joinChannel)}</select>
      <label for="jlDeleteSeconds">${t("Segundos para deletar a mensagem (Deixe em 0 para nunca deletar)")}</label>
      <input type="number" id="jlDeleteSeconds" min="0" max="604800" step="1"
        value="${config.deleteAfterSeconds}" ${opts.demo && opts.enabled ? "" : "disabled"}
        aria-describedby="jlDeleteHint">
      <p id="jlDeleteHint"><small>${pending ? `🔒 ${esc(t(pending))}` : t("0 = nunca deletar.")}</small></p>
      ${messageCard("entrada")}
    </article>
    <article class="card">
      ${jlSwitch("jlLeaveEnabled", "Ativar as mensagens quando alguém sair",
        "Publica a mensagem de despedida no canal escolhido.", config.leaveEnabled, !opts.enabled)}
      <label for="jlLeaveChannel">${t("Canal de saída")}</label>
      <select class="inline" id="jlLeaveChannel" ${dis}>${channelOptions(config.leaveChannel)}</select>
      ${messageCard("saida")}
    </article>
    <article class="card">
      ${jlSwitch("jlDmEnabled",
        "Ativar as mensagens enviadas nas mensagens diretas do usuário quando alguém entrar",
        "Útil para mostrar informações básicas sobre o servidor sem encher o chat toda vez que alguém entra.",
        config.dmEnabled, !opts.demo || !opts.enabled, pending || undefined)}
      ${messageCard("dm")}
    </article>
    <button type="button" class="btn btn-pink" id="jlSave" ${dis}>${t("Salvar alterações")}</button>
    <p><small>${opts.demo
      ? t("Demonstração: salvar guarda só em memória, por servidor.")
      : t("Só persiste o que for salvo; edição não salva é perdida ao perder a sessão.")}</small></p>`;
}

interface EditorSession {
  kind: JoinLeaveKind;
  draft: JoinLeaveMessage;
  view: MessageEditorView;
  layout: MessageLayout;
  panel: "editor" | "templates" | "confirm-template" | "import" | "import-json";
  pendingTemplateId: string | null;
  error: string | null;
  testResult: string | null;
  /** Real: só conteúdo/título/descrição/cor/imagem do 1º embed persistem. */
  lockedExtras: boolean;
  onSave: (message: JoinLeaveMessage) => Promise<void>;
}
let editorSession: EditorSession | null = null;

function editorField(label: string, id: string, value: string, disabled = false): string {
  return `<label for="${id}">${esc(t(label))}</label>
    <input type="text" id="${id}" value="${esc(value)}" ${disabled ? "disabled" : ""}>`;
}

function renderEditor(): void {
  const session = editorSession;
  if (!session) return;
  const body = $("#messageEditorBody");
  const draft = session.draft;
  const ctx = placeholderContext();
  const locked = session.lockedExtras;
  const toolbar = `<div class="editor-toolbar" role="group" aria-label="${esc(t("Editor de Mensagem"))}">
      <button type="button" class="btn btn-pink" data-ed="templates" ${locked ? "disabled" : ""}>${t("Template de Mensagens")}</button>
      <button type="button" class="btn btn-pink" data-ed="import" ${locked ? "disabled" : ""}>${t("Importar")}</button>
      <button type="button" class="btn btn-pink" data-ed="toggle-view">${t("Alterar modo de edição")}</button>
      <button type="button" class="btn btn-pink" data-ed="test">${t("Testar Mensagem")}</button>
      <button type="button" class="btn btn-pink" data-ed="toggle-layout">${session.layout === "vertical" ? t("Visualização na Horizontal") : t("Visualização na Vertical")}</button>
      <button type="button" class="btn btn-pink" data-ed="format-json" ${session.view === "json" ? "" : "disabled"}>${t("Formatar JSON")}</button>
    </div>`;
  let main = "";
  if (session.panel === "templates") {
    main = `<h3>${t("Templates de Mensagens")}</h3>
      <p>${t("Sem criatividade? Então pegue um template!")}</p>
      <div class="editor-templates">${MESSAGE_TEMPLATES.map((template) =>
        `<button type="button" class="btn btn-pink" data-ed-template="${esc(template.id)}">${esc(t(template.label))}</button>`).join("")}</div>`;
  } else if (session.panel === "confirm-template") {
    main = `<h3>${t("Você realmente quer substituir?")}</h3>
      <p>${t("Ao aplicar o template, a sua mensagem atual será perdida! A não ser que você tenha copiado ela para outro lugar.")}</p>
      <div class="editor-actions">
        <button type="button" class="btn btn-ghost" data-ed="back">${t("Fechar")}</button>
        <button type="button" class="btn btn-pink" data-ed="apply-template">${t("Aplicar")}</button>
      </div>`;
  } else if (session.panel === "import") {
    main = `<h3>${t("Importar")}</h3><p>${t("Qual mensagem você deseja importar?")}</p>
      <button type="button" class="btn btn-pink" data-ed="import-json">${t("Embed em JSON (de outro bot)")}</button>`;
  } else if (session.panel === "import-json") {
    main = `<h3>${t("Embed em JSON (de outro bot)")}</h3>
      <label for="edImportJson">${t("Cole o JSON da mensagem ou do embed")}</label>
      <textarea id="edImportJson" rows="8" placeholder='{"content":"Bem-vindo(a) : {@user}!","embeds":[]}'></textarea>
      <div class="editor-actions">
        <button type="button" class="btn btn-ghost" data-ed="back">${t("Fechar")}</button>
        <button type="button" class="btn btn-pink" data-ed="do-import">${t("Importar")}</button>
      </div>`;
  } else {
    const embedsHtml = draft.embeds.map((embed, i) => `
      <fieldset class="editor-embed" data-embed="${i}">
        <legend>${t("Embed")} ${i + 1}</legend>
        <label for="edColor${i}">${t("Cor")}</label>
        <div class="editor-colors">
          <input type="color" id="edColor${i}" data-embed-color="${i}" value="${esc(embed.color)}">
          ${EMBED_COLORS.map((color) => `<button type="button" class="color-swatch"
            data-embed-swatch="${i}" data-color="${color}" style="background:${color}"
            aria-label="${esc(t("Cor"))} ${color}" aria-pressed="${embed.color === color}"></button>`).join("")}
        </div>
        ${editorField("Nome do Autor", `edAuthorName${i}`, embed.authorName, locked)}
        ${editorField("URL do Autor", `edAuthorUrl${i}`, embed.authorUrl, locked)}
        ${editorField("URL do Ícone do Autor", `edAuthorIcon${i}`, embed.authorIconUrl, locked)}
        ${editorField("Título", `edTitle${i}`, embed.title)}
        ${editorField("URL do Título", `edTitleUrl${i}`, embed.titleUrl, locked)}
        <label for="edDescription${i}">${t("Descrição")}</label>
        <textarea id="edDescription${i}" rows="3">${esc(embed.description)}</textarea>
        <div class="editor-insert" role="group" aria-label="${esc(t("Inserir menção"))}">
          <button type="button" class="btn btn-ghost" data-ed-insert="channel" ${locked ? "disabled" : ""}>${t("Canais")}</button>
          <button type="button" class="btn btn-ghost" data-ed-insert="role" ${locked ? "disabled" : ""}>${t("Cargos")}</button>
          <button type="button" class="btn btn-ghost" data-ed-insert="emoji" ${locked ? "disabled" : ""}>${t("Emojis")}</button>
        </div>
        <h4>Fields</h4>
        ${embed.fields.map((field, j) => `<div class="editor-field-row">
          ${editorField("Nome do field", `edFieldName${i}-${j}`, field.name, locked)}
          ${editorField("Valor do field", `edFieldValue${i}-${j}`, field.value, locked)}
          <label class="editor-inline"><input type="checkbox" id="edFieldInline${i}-${j}"
            ${field.inline ? "checked" : ""} ${locked ? "disabled" : ""}> ${t("Na mesma linha (inline)")}</label>
          <button type="button" class="btn btn-ghost" data-ed-remove-field="${i}:${j}" ${locked ? "disabled" : ""}>${t("Remover field")}</button>
        </div>`).join("")}
        <button type="button" class="btn btn-pink" data-ed-add-field="${i}" ${locked ? "disabled" : ""}>${t("Adicionar Field")}</button>
        ${editorField("URL da Imagem", `edImage${i}`, embed.imageUrl)}
        ${editorField("URL da Thumbnail", `edThumbnail${i}`, embed.thumbnailUrl, locked)}
        ${editorField("Texto do Rodapé", `edFooter${i}`, embed.footerText, locked)}
        ${editorField("URL do Ícone do Rodapé", `edFooterIcon${i}`, embed.footerIconUrl, locked)}
        <button type="button" class="btn btn-ghost" data-ed-remove-embed="${i}" ${locked ? "disabled" : ""}>${t("Remover")}</button>
      </fieldset>`).join("");
    const buttonsHtml = draft.buttonRows.map((row, r) => `
      <fieldset class="editor-embed"><legend>${t("Linha de botões")} ${r + 1}</legend>
        ${row.map((button, b) => `<div class="editor-field-row">
          ${editorField("Rótulo do botão", `edBtnLabel${r}-${b}`, button.label, locked)}
          ${editorField("URL do botão", `edBtnUrl${r}-${b}`, button.url, locked)}
          ${editorField("Emoji do botão", `edBtnEmoji${r}-${b}`, button.emoji, locked)}
          <button type="button" class="btn btn-ghost" data-ed-remove-button="${r}:${b}" ${locked ? "disabled" : ""}>${t("Remover botão")}</button>
        </div>`).join("")}
        <button type="button" class="btn btn-pink" data-ed-add-button="${r}" ${locked ? "disabled" : ""}>${t("Adicionar botão")}</button>
        <button type="button" class="btn btn-ghost" data-ed-remove-row="${r}" ${locked ? "disabled" : ""}>${t("Remover linha")}</button>
      </fieldset>`).join("");
    const editorMain = session.view === "json"
      ? `<label for="edJson">${t("Conteúdo da Mensagem em JSON")}</label>
         <textarea id="edJson" rows="12" spellcheck="false">${esc(messageToJson(draft))}</textarea>`
      : `<label for="edContent">${t("Conteúdo da Mensagem")}</label>
         <textarea id="edContent" rows="3">${esc(draft.content)}</textarea>
         <div class="editor-insert" role="group" aria-label="${esc(t("Inserir menção"))}">
           <button type="button" class="btn btn-ghost" data-ed-insert="channel" ${locked ? "disabled" : ""}>${t("Canais")}</button>
           <button type="button" class="btn btn-ghost" data-ed-insert="role" ${locked ? "disabled" : ""}>${t("Cargos")}</button>
           <button type="button" class="btn btn-ghost" data-ed-insert="emoji" ${locked ? "disabled" : ""}>${t("Emojis")}</button>
         </div>
         ${embedsHtml}${buttonsHtml}
         <div class="editor-actions">
           <button type="button" class="btn btn-pink" data-ed="add-embed" ${locked ? "disabled" : ""}>${t("Adicionar Embed")}</button>
           <button type="button" class="btn btn-pink" data-ed="add-row" ${locked ? "disabled" : ""}>${t("Adicionar Linha de Botões")} (${draft.buttonRows.length}/5)</button>
         </div>`;
    main = `
      <fieldset class="editor-mode"><legend>${t("Modo de Mensagem")}</legend>
        <label class="row row-soft"><span><strong>${t("Modo Básico")}</strong>
          <small>${t("Mensagens com texto, embeds e botões")}</small></span>
          <input type="radio" name="edMode" value="basico" ${draft.mode === "basico" ? "checked" : ""} ${locked ? "disabled" : ""}></label>
        <label class="row row-soft"><span><strong>${t("Modo Components V2 (Avançado)")}</strong>
          <small>${t("Mensagens usando o novo sistema de Components V2 do Discord, com texto, botões, seções, galerias, separadores e containers")}</small></span>
          <input type="radio" name="edMode" value="components-v2" ${draft.mode === "components-v2" ? "checked" : ""} ${locked ? "disabled" : ""}></label>
      </fieldset>
      ${locked ? `<p><small>🔒 ${esc(t(JOIN_LEAVE_PENDING_REASON))} ${t("Neste servidor, persistem conteúdo, título, descrição, cor e imagem do primeiro embed; templates, importar, fields, botões e Components V2 aguardam endpoint.")}</small></p>` : ""}
      <div class="editor-layout editor-${session.layout}">
        <div class="editor-form">${editorMain}</div>
        <div class="editor-preview"><h3>${t("Pré-visualização da Mensagem")}</h3>
          <div id="edPreview">${messagePreviewHtml(draft, ctx)}</div></div>
      </div>
      <details class="editor-placeholders">
        <summary>${t("Quais variáveis/placeholders eu posso usar?")}</summary>
        <div class="table-wrap"><table>
          <tr><th>Placeholder</th><th>${t("Valor")}</th><th>${t("Descrição")}</th></tr>
          ${MESSAGE_PLACEHOLDERS.map((info) => `<tr>
            <td><code>${esc(info.placeholder)}</code></td>
            <td>${esc(renderPlaceholders(info.placeholder.split(",")[0]?.trim() ?? "", ctx))}</td>
            <td>${esc(t(info.description))}</td></tr>`).join("")}
        </table></div>
      </details>
      <div class="editor-actions">
        <button type="button" class="btn btn-ghost" data-ed="close">${t("Fechar")}</button>
        <button type="button" class="btn btn-pink" data-ed="save">${t("Salvar mensagem")}</button>
      </div>`;
  }
  body.innerHTML = `<h2 id="messageEditorTitle">${t("Editor de Mensagem")}</h2>
    <p class="subtitle">${esc(t(JL_KIND_LABELS[session.kind]))}</p>
    ${toolbar}
    ${session.error ? `<p class="editor-error" role="alert">⚠️ ${esc(t(session.error))}</p>` : ""}
    ${session.testResult ? `<p role="status">🧪 ${esc(t(session.testResult))}</p>` : ""}
    ${main}`;
  enhanceAccessibility(body);
  bindEditor();
}

/** Lê o formulário/JSON de volta para o rascunho; false se JSON inválido. */
function syncEditorDraft(): boolean {
  const session = editorSession;
  if (!session || session.panel !== "editor") return true;
  session.error = null;
  if (session.view === "json") {
    const text = document.querySelector<HTMLTextAreaElement>("#edJson")?.value ?? "";
    try {
      session.draft = messageFromJson(text);
      return true;
    } catch (error) {
      session.error = error instanceof Error ? error.message : "JSON inválido: confira vírgulas e aspas.";
      return false;
    }
  }
  const value = (id: string): string =>
    document.querySelector<HTMLInputElement | HTMLTextAreaElement>(`#${CSS.escape(id)}`)?.value ?? "";
  const draft = session.draft;
  draft.content = value("edContent");
  const mode = document.querySelector<HTMLInputElement>('input[name="edMode"]:checked');
  if (mode) draft.mode = mode.value === "components-v2" ? "components-v2" : "basico";
  draft.embeds.forEach((embed, i) => {
    embed.color = value(`edColor${i}`) || embed.color;
    embed.authorName = value(`edAuthorName${i}`);
    embed.authorUrl = value(`edAuthorUrl${i}`);
    embed.authorIconUrl = value(`edAuthorIcon${i}`);
    embed.title = value(`edTitle${i}`);
    embed.titleUrl = value(`edTitleUrl${i}`);
    embed.description = value(`edDescription${i}`);
    embed.imageUrl = value(`edImage${i}`);
    embed.thumbnailUrl = value(`edThumbnail${i}`);
    embed.footerText = value(`edFooter${i}`);
    embed.footerIconUrl = value(`edFooterIcon${i}`);
    embed.fields.forEach((field, j) => {
      field.name = value(`edFieldName${i}-${j}`);
      field.value = value(`edFieldValue${i}-${j}`);
      field.inline = document.querySelector<HTMLInputElement>(
        `#${CSS.escape(`edFieldInline${i}-${j}`)}`)?.checked ?? false;
    });
  });
  draft.buttonRows.forEach((row, r) => row.forEach((button, b) => {
    button.label = value(`edBtnLabel${r}-${b}`);
    button.url = value(`edBtnUrl${r}-${b}`);
    button.emoji = value(`edBtnEmoji${r}-${b}`);
  }));
  return true;
}

function refreshEditorPreview(): void {
  const session = editorSession;
  if (!session || session.panel !== "editor") return;
  if (!syncEditorDraft()) return;
  const preview = document.querySelector("#edPreview");
  if (preview) preview.innerHTML = messagePreviewHtml(session.draft, placeholderContext());
}

function bindEditor(): void {
  const session = editorSession;
  if (!session) return;
  const body = $("#messageEditorBody");
  body.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>("input, textarea")
    .forEach((field) => field.addEventListener("input", refreshEditorPreview));
  body.querySelectorAll<HTMLElement>("[data-ed]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const action = btn.dataset.ed ?? "";
      if (action === "close") { closeModal("#messageEditorModal"); editorSession = null; return; }
      if (action === "back") { session.panel = "editor"; session.error = null; renderEditor(); return; }
      if (action === "templates" || action === "import") {
        if (!syncEditorDraft()) { renderEditor(); return; }
        session.panel = action; renderEditor(); return;
      }
      if (action === "import-json") { session.panel = "import-json"; renderEditor(); return; }
      if (action === "do-import") {
        const text = document.querySelector<HTMLTextAreaElement>("#edImportJson")?.value ?? "";
        try {
          session.draft = messageFromJson(text);
          session.panel = "editor"; session.error = null;
          session.testResult = "Mensagem importada; confira a prévia e salve.";
        } catch (error) {
          session.error = error instanceof Error ? error.message : "JSON inválido: confira vírgulas e aspas.";
        }
        renderEditor(); return;
      }
      if (action === "apply-template") {
        const template = session.pendingTemplateId
          ? messageTemplateById(session.pendingTemplateId) : null;
        if (template) session.draft = cloneJoinLeaveMessage(template.message);
        session.pendingTemplateId = null;
        session.panel = "editor"; session.error = null;
        renderEditor(); return;
      }
      if (!syncEditorDraft()) { renderEditor(); return; }
      if (action === "toggle-view") {
        session.view = session.view === "visual" ? "json" : "visual";
      } else if (action === "toggle-layout") {
        session.layout = session.layout === "vertical" ? "horizontal" : "vertical";
      } else if (action === "format-json") {
        const area = document.querySelector<HTMLTextAreaElement>("#edJson");
        if (area) {
          try { area.value = formatMessageJson(area.value); session.error = null; }
          catch (error) {
            session.error = error instanceof Error ? error.message : "JSON inválido: confira vírgulas e aspas.";
          }
        }
        renderEditor(); return;
      } else if (action === "test") {
        const errors = validateJoinLeaveMessage(session.draft);
        session.error = errors[0] ?? null;
        session.testResult = errors.length ? null
          : "Teste OK: a prévia mostra como a Sophia enviaria (demonstração, nada foi postado).";
      } else if (action === "add-embed") {
        session.draft.embeds.push(emptyEmbed({ description: "A Sophia é muito fofa! 🦉" }));
      } else if (action === "add-row") {
        if (session.draft.buttonRows.length >= 5) {
          session.error = "Máximo de 5 linhas de botões.";
        } else {
          session.draft.buttonRows.push([{ label: "Abrir", url: "https://discord.com", emoji: "🔗" }]);
        }
      } else if (action === "save") {
        const errors = validateJoinLeaveMessage(session.draft);
        if (errors.length) { session.error = errors[0] ?? null; renderEditor(); return; }
        const draft = cloneJoinLeaveMessage(session.draft);
        void session.onSave(draft).then(() => {
          closeModal("#messageEditorModal");
          editorSession = null;
        });
        return;
      }
      renderEditor();
    });
  });
  body.querySelectorAll<HTMLElement>("[data-ed-template]").forEach((btn) => {
    btn.addEventListener("click", () => {
      session.pendingTemplateId = btn.dataset.edTemplate ?? null;
      session.panel = "confirm-template";
      renderEditor();
    });
  });
  body.querySelectorAll<HTMLElement>("[data-ed-insert]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const insert = btn.dataset.edInsert === "channel" ? "#entrada"
        : btn.dataset.edInsert === "role" ? "@Membro" : "🦉";
      const area = document.querySelector<HTMLTextAreaElement>("#edContent");
      if (area) {
        area.value = `${area.value}${area.value && !area.value.endsWith(" ") ? " " : ""}${insert}`;
        refreshEditorPreview();
        area.focus();
      }
    });
  });
  const structural = (selector: string, fn: (parts: string[]) => void): void => {
    body.querySelectorAll<HTMLElement>(selector).forEach((btn) => {
      btn.addEventListener("click", () => {
        if (!syncEditorDraft()) { renderEditor(); return; }
        const raw = btn.dataset.edRemoveEmbed ?? btn.dataset.edAddField
          ?? btn.dataset.edRemoveField ?? btn.dataset.edAddButton
          ?? btn.dataset.edRemoveButton ?? btn.dataset.edRemoveRow ?? "";
        fn(raw.split(":"));
        renderEditor();
      });
    });
  };
  structural("[data-ed-remove-embed]", ([i]) => session.draft.embeds.splice(Number(i), 1));
  structural("[data-ed-add-field]", ([i]) =>
    session.draft.embeds[Number(i)]?.fields.push({ name: "Novo field", value: "Valor", inline: false }));
  structural("[data-ed-remove-field]", ([i, j]) =>
    session.draft.embeds[Number(i)]?.fields.splice(Number(j), 1));
  structural("[data-ed-add-button]", ([r]) =>
    session.draft.buttonRows[Number(r)]?.push({ label: "Abrir", url: "https://discord.com", emoji: "" }));
  structural("[data-ed-remove-button]", ([r, b]) =>
    session.draft.buttonRows[Number(r)]?.splice(Number(b), 1));
  structural("[data-ed-remove-row]", ([r]) => session.draft.buttonRows.splice(Number(r), 1));
  body.querySelectorAll<HTMLElement>("[data-embed-swatch]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!syncEditorDraft()) { renderEditor(); return; }
      const embed = session.draft.embeds[Number(btn.dataset.embedSwatch)];
      if (embed && btn.dataset.color) embed.color = btn.dataset.color;
      renderEditor();
    });
  });
}

function openMessageEditor(
  kind: JoinLeaveKind,
  message: JoinLeaveMessage,
  lockedExtras: boolean,
  onSave: (message: JoinLeaveMessage) => Promise<void>,
): void {
  editorSession = {
    kind, draft: cloneJoinLeaveMessage(message), view: "visual",
    layout: "horizontal", panel: "editor", pendingTemplateId: null,
    error: null, testResult: null, lockedExtras, onSave,
  };
  renderEditor();
  openModal("#messageEditorModal");
}

function demoJoinLeaveConfig(): JoinLeaveConfig {
  const guildId = state.selectedGuildId ?? "demo-mab-geek";
  state.demo.joinLeaveByGuild[guildId] ??= defaultJoinLeaveConfig();
  return state.demo.joinLeaveByGuild[guildId] as JoinLeaveConfig;
}

function bindJoinLeave(
  config: JoinLeaveConfig,
  opts: JoinLeaveViewOptions & {
    onSaveConfig: (config: JoinLeaveConfig) => Promise<void>;
    onSaveMessage: (kind: JoinLeaveKind, message: JoinLeaveMessage) => Promise<void>;
  },
): void {
  const readForm = (): boolean => {
    config.joinEnabled = document.querySelector<HTMLInputElement>("#jlJoinEnabled")?.checked ?? config.joinEnabled;
    config.leaveEnabled = document.querySelector<HTMLInputElement>("#jlLeaveEnabled")?.checked ?? config.leaveEnabled;
    config.dmEnabled = document.querySelector<HTMLInputElement>("#jlDmEnabled")?.checked ?? config.dmEnabled;
    config.joinChannel = document.querySelector<HTMLSelectElement>("#jlJoinChannel")?.value ?? config.joinChannel;
    config.leaveChannel = document.querySelector<HTMLSelectElement>("#jlLeaveChannel")?.value ?? config.leaveChannel;
    const seconds = Number(document.querySelector<HTMLInputElement>("#jlDeleteSeconds")?.value ?? 0);
    if (!validDeleteAfterSeconds(seconds)) {
      toast(t("Segundos para deletar precisa ser um inteiro entre 0 e 604800."));
      return false;
    }
    config.deleteAfterSeconds = seconds;
    return true;
  };
  document.querySelectorAll<HTMLElement>("[data-jl-edit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const kind = (btn.dataset.jlEdit ?? "entrada") as JoinLeaveKind;
      if (!readForm()) return;
      openMessageEditor(kind, config.messages[kind], !opts.demo, async (message) => {
        config.messages[kind] = message;
        await opts.onSaveMessage(kind, message);
      });
    });
  });
  document.querySelector("#jlSave")?.addEventListener("click", () => {
    if (!readForm()) return;
    void opts.onSaveConfig(config);
  });
}

/* ---------------- Demonstração (sem back-end, sinalizada) ---------------- */

function demoSwitch(key: string, label: string, desc: string): string {
  const checked = state.demo.toggles[key] ?? true;
  return `<div class="row row-soft"><span>${esc(t(label))}<small>${esc(t(desc))}</small></span>
    <label class="switch"><input type="checkbox" data-demo-toggle="${esc(key)}" ${checked ? "checked" : ""}><span></span></label></div>`;
}

function demoView(moduleId: ModuleId): string {
  const note = `<p class="subtitle">🧪 ${t("Demonstração — dados de exemplo, sem acesso real ao Discord.")}</p>`;
  switch (moduleId) {
    case "visao-geral":
      return `<div class="overview-hero"><div><h2>${t("Visão geral")}</h2>
        <p class="subtitle">${t("Use o menu lateral para configurar as funcionalidades deste servidor.")}</p>${note}</div>
        <div class="overview-art" aria-hidden="true">🦉<span>⭐</span></div></div><div class="panel-grid">
        <article class="card"><h3>👥 Membros ativos</h3><p class="metric">1.284</p><p>+12% esta semana</p></article>
        <article class="card"><h3>💬 Mensagens hoje</h3><p class="metric">3.412</p><p>+8% vs. ontem</p></article>
        <article class="card"><h3>🎟️ Tickets resolvidos</h3><p class="metric">27</p><p>Tempo médio de 4 min</p></article>
        <article class="card"><h3>🟢 Ativos agora</h3><p class="metric">89</p><p>Em canais de texto e voz</p></article></div>`;
    case "comunidade": {
      const panels = state.demo.reactionPanels;
      const editing = panels.find((x) => x.id === state.demo.reactionEditingId) ?? null;
      const draft: ReactionRoleDraft = editing
        ? { title: editing.title, description: editing.description,
            channelId: editing.channel, mode: editing.mode, pairs: editing.pairs }
        : (state.demo.reactionDraft ?? { title: "", description: "",
            channelId: "#pegar-cargos", mode: "unique",
            pairs: [{ emoji: "🎮", roleId: "Jogador", label: "Jogador" }] });
      const roleOptions = (selected: string): string =>
        `<option value="">${t("Escolha o cargo")}</option>` + state.demo.roles
          .map((r) => `<option value="${esc(r.name)}" ${r.name === selected ? "selected" : ""}>${esc(r.name)}</option>`).join("");
      return `<h2>${t("Comunidade · Cargos por reação")}</h2>${note}
        <p class="subtitle">${t("Crie, edite, exclua e simule painéis. No modo unique, escolher um cargo remove os outros do painel.")}</p>
        <div class="panel-grid">
          <div>${panels.map((panel) => `<article class="card">
              <h3>${esc(panel.title)}</h3>
              <p><small>${esc(panel.channel)} · ${t("Modo")} ${esc(panel.mode)} · ${panel.published ? t("publicado") : t("não publicado")}</small></p>
              ${reactionPreviewHtml(panel.title, panel.description, panel.mode, panel.pairs,
                state.demo.reactionSimulated[panel.id] ?? [], panel.id)}
              <p>
                <button class="btn btn-ghost" data-demo-panel-edit="${esc(panel.id)}">${t("Editar")}</button>
                <button class="btn btn-pink" data-demo-panel-publish="${esc(panel.id)}">${t("Publicar")}</button>
                <button class="btn btn-ghost" data-demo-panel-delete="${esc(panel.id)}">${t("Excluir")}</button>
              </p></article>`).join("")
            || `<article class="card"><p>${t("Nenhum painel ainda. Crie o primeiro no formulário.")}</p></article>`}
            <article class="card"><h4>Autorole</h4>
              ${demoSwitch("autorole", "Autorole ao entrar", "Entrega cargos automaticamente a novos membros.")}
              <label>${t("Cargos do autorole")}</label><input type="text" value="@Membro, @Novato">
            </article>
          </div>
          <article class="card" id="reactionForm"><h3>${editing ? t("Editar painel") : t("Novo painel")}</h3>
            <label for="reactionTitle">${t("Título")}</label>
            <input type="text" id="reactionTitle" value="${esc(draft.title)}" placeholder="Ex.: Escolha seu cargo!">
            <label for="reactionDescription">${t("Descrição")}</label>
            <textarea id="reactionDescription" rows="2">${esc(draft.description)}</textarea>
            <label for="reactionChannel">${t("Canal de publicação")}</label>
            <select class="inline" id="reactionChannel">
              ${["#pegar-cargos", "#geral", "#anuncios"].map((c) =>
                `<option value="${c}" ${c === draft.channelId ? "selected" : ""}>${c}</option>`).join("")}
            </select>
            <label for="reactionMode">${t("Modo")}</label>
            <select class="inline" id="reactionMode">
              ${["unique", "normal", "binding", "verify", "drop", "reversed"].map((mode) =>
                `<option value="${mode}" ${mode === draft.mode ? "selected" : ""}>${mode}${mode === "unique" ? ` — ${t("escolha exclusiva")}` : ""}</option>`).join("")}
            </select>
            <h4>${t("Pares emoji → cargo")}</h4>
            <div id="reactionPairs">${draft.pairs.map((pair, i) =>
              reactionPairRowHtml(pair, i, roleOptions(pair.roleId))).join("")}</div>
            <button type="button" class="btn btn-ghost" id="addReactionPair">${t("Adicionar par")}</button>
            <h4>${t("Prévia e simulação")}</h4>
            <div id="reactionDraftPreview">${reactionPreviewHtml(
              draft.title, draft.description, draft.mode, draft.pairs,
              state.demo.reactionSimulated["rascunho"] ?? [], "rascunho")}</div>
            <p role="status" id="reactionFormStatus"></p>
            <button class="btn btn-pink" id="saveReactionPanel">${editing ? t("Salvar alterações") : t("Criar painel")}</button>
            ${editing ? `<button class="btn btn-ghost" id="cancelReactionEdit">${t("Cancelar edição")}</button>` : ""}
          </article>
        </div>`;
    }
    case "moderacao":
      return `<h2>🛡️ ${t("Moderação")}</h2>${note}
        <p class="subtitle">${MODERATION_PANELS.map((panel) =>
          `<span class="subfunction-chip">${panel.icon} ${esc(t(panel.label))}</span>`).join(" ")}</p>
        <div class="panel-grid">
        <article class="card"><h3>🚫 ${t("Bloqueador de convites")}</h3>
          ${demoSwitch("invite-blocker", "Bloquear convites de outros servidores", "Remove links discord.gg não autorizados.")}
          ${demoSwitch("antispam", "Filtro antispam", "Detecta flood e mensagens repetidas.")}
          ${demoSwitch("links", "Bloquear links suspeitos", "Remove links fora da lista permitida.")}
          <label>Palavras bloqueadas</label><input type="text" id="blockedWord" placeholder="termo">
        </article>
        <article class="card"><h3>🪤 ${t("Canais armadilha")}</h3>
          ${demoSwitch("trap-channel", "Canal armadilha ativo", "Quem postar em #armadilha é silenciado (anti-bot).")}
          <label>Canal</label><select class="inline"><option>#armadilha</option><option>#verificacao</option></select>
          <label>Ação</label><select class="inline"><option>Silenciar</option><option>Expulsar</option><option>Banir</option></select>
        </article>
        <article class="card"><h3>⚠️ ${t("Punições e avisos")}</h3>
          <label>Membro</label><input type="text" id="punishMember" placeholder="@membro">
          <label>Tipo</label><select class="inline" id="punishType"><option>Aviso</option><option>Silêncio 10min</option><option>Expulsão</option><option>Banimento</option></select>
          <label>Motivo</label><select class="inline" id="punishReason">${state.demo.reasons.map((r) => `<option>${esc(r)}</option>`).join("")}</select>
          <button class="btn btn-pink" id="applyPunishment">Aplicar punição</button>
          <h4>📝 ${t("Motivos predefinidos")}</h4>
          ${state.demo.reasons.map((r, i) => `<div class="row row-soft"><span>${esc(r)}</span>
            <button class="btn btn-ghost" data-reason-delete="${i}" aria-label="Excluir motivo ${esc(r)}">🗑️</button></div>`).join("")}
          <label>Novo motivo</label><input type="text" id="newReason" placeholder="Ex.: Divulgação">
          <button class="btn btn-ghost" id="addReason">Adicionar motivo</button>
        </article>
        <article class="card"><h3>📕 ${t("Registro de punições")}</h3>
          ${state.demo.punishments.map((x) => `<div class="row row-pink-soft"><span>⚠️ ${esc(x.member)} — ${esc(x.type)}<small>${esc(x.when)} · ${esc(x.reason)}</small></span></div>`).join("")}
          <h4>🧾 ${t("Registro de eventos")}</h4>
          <p><small>Eventos completos em <strong>Registro de Auditoria</strong> no menu do servidor.</small></p>
        </article></div>`;
    case "seguranca":
      return `<h2>${t("Permissões")}</h2>${note}` + permissionMatrixView()
        + `<article class="card">${demoSwitch("mfa", "Exigir verificação em duas etapas", "Para perfis com permissão de publicação.")}</article>`;
    case "suporte": {
      const tickets = state.demo.tickets;
      return `<h2>Suporte</h2>${note}<div class="panel-grid">
        <article class="card"><h3>Tickets (${tickets.length})</h3>
          ${tickets.map((t) => `<div class="row row-soft"><span>🎟️ ${esc(t.title)}<small>${esc(t.status)}</small></span></div>`).join("")}
        </article>
        <article class="card"><h3>Abrir ticket de teste</h3>
          <label>Categoria</label><select class="inline" id="ticketCategory">
          <option>${t("Dúvida")}</option><option>${t("Problema técnico")}</option><option>${t("Plano Premium")}</option></select>
          <label>Prioridade</label><select class="inline" id="ticketPriority">
          <option>${t("Normal")}</option><option>${t("Alta")}</option><option>${t("Urgente")}</option></select>
          <label>Assunto</label><input type="text" id="ticketTitle" placeholder="${esc(t("Descreva o problema"))}">
          <button class="btn btn-pink" id="addTicket">Abrir ticket</button>
        </article></div>`;
    }
    case "conteudo":
      return `<h2>Conteúdo</h2>${note}<div class="panel-grid">
        <article class="card"><h3>Nova mensagem programada</h3>
          <label>${t("Título")}</label><input type="text" id="postTitle" placeholder="${esc(t("Ex.: Live hoje às 20h!"))}">
          <label>${t("Texto")}</label><textarea id="postBody" rows="4" placeholder="Escreva o anúncio…"></textarea>
          <label>Canal</label><select class="inline" id="postChannel"><option>#anuncios</option><option>#novidades</option></select>
          <label>Data e hora</label><input type="text" id="postWhen" placeholder="2027-01-10 20:00">
          <button class="btn btn-pink" data-demo-toast="Mensagem programada (demonstração) ✅">Programar envio</button>
        </article>
        <article class="card"><h3>Prévia</h3><div class="embed"><span class="tag">Sophia · BOT</span>
          <h3 id="postPreviewTitle">Seu título aqui</h3><p id="postPreviewBody">O texto do anúncio aparece nesta prévia.</p></div>
        </article></div>`;
    case "engajamento": {
      const config = demoJoinLeaveConfig();
      const access = joinLeaveAccess({ demo: true, canManage: true, readOnly: false });
      return joinLeaveView(config, { demo: true, enabled: access.enabled, reason: access.reason })
        + `<article class="card">${demoSwitch("levels", "Sistema de níveis", "XP por mensagem e cargos por nível.")}</article>`;
    }
    case "voz":
      return `<h2>Voz</h2>${note}<div class="panel-grid">
        <article class="card"><h3>🎙️ Sala principal</h3><p class="metric">23</p><p>membros conectados agora</p></article>
        <article class="card"><h3>🎮 Sala de jogos</h3><p class="metric">11</p><p>membros conectados agora</p></article>
        <article class="card"><h3>⏱️ Tempo em voz (semana)</h3><p class="metric">412h</p><p>+18% vs. semana anterior</p></article>
        <article class="card"><h3>Salas temporárias</h3>
          ${demoSwitch("tempVoice", "Criar sala ao entrar", t("Sala própria que some ao esvaziar."))}
          <label>Limite padrão de membros</label><input type="text" placeholder="${esc(t("0 = sem limite"))}">
          <button class="btn btn-pink" data-demo-toast="Voz salva (demonstração) ✅">Salvar voz</button></article></div>`;
    case "registros":
      return note + auditView(DEMO_AUDIT, true);
    case "conta":
      return `<h2>Conta</h2>${note}<article class="card"><h3 class="identity-row">${avatarHtml(currentIdentity(), "identity-avatar")} ${esc(identityLabel(currentIdentity()))}</h3>
        <p>${esc(currentIdentity().handle)} · Servidor principal: <strong>${esc(selectedGuildName())}</strong></p>
        ${demoSwitch("notifications", "Notificações do painel", "Avisos de tickets e ações de moderação.")}
        </article>`;
    case "plano":
      return note + premiumView(true);
  }
}

function bindDemo(moduleId: ModuleId): void {
  document.querySelector("#applyPunishment")?.addEventListener("click", () => {
    const member = $<HTMLInputElement>("#punishMember").value.trim();
    if (!member) { toast(t("Informe o membro.")); return; }
    state.demo.punishments.unshift({
      member,
      type: $<HTMLSelectElement>("#punishType").value,
      reason: $<HTMLSelectElement>("#punishReason").value,
      when: "agora",
    });
    toast(t("Punição registrada (demonstração) ⚠️"));
    void openModule("moderacao");
  });
  document.querySelector("#addReason")?.addEventListener("click", () => {
    const reason = $<HTMLInputElement>("#newReason").value.trim();
    if (!reason) return;
    state.demo.reasons.push(reason);
    void openModule("moderacao");
  });
  document.querySelectorAll<HTMLElement>("[data-reason-delete]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.demo.reasons.splice(Number(btn.dataset.reasonDelete), 1);
      void openModule("moderacao");
    });
  });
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
    const pairsByPanel = new Map<string, ReactionRoleDraftPair[]>();
    for (const panel of state.demo.reactionPanels) pairsByPanel.set(panel.id, panel.pairs);
    const editing = state.demo.reactionPanels
      .find((x) => x.id === state.demo.reactionEditingId);
    pairsByPanel.set("rascunho", editing?.pairs ?? state.demo.reactionDraft?.pairs ?? []);
    bindReactionSimulation(pairsByPanel, () => void openModule("comunidade"));
    const form = document.querySelector<HTMLElement>("#reactionForm");
    const syncDraft = (): ReactionRoleDraft => {
      const draft = form ? readReactionDraft(form) : (state.demo.reactionDraft as ReactionRoleDraft);
      if (!state.demo.reactionEditingId) state.demo.reactionDraft = draft;
      return draft;
    };
    form?.addEventListener("input", () => {
      const draft = syncDraft();
      const preview = document.querySelector("#reactionDraftPreview");
      if (preview) {
        preview.innerHTML = reactionPreviewHtml(
          draft.title, draft.description, draft.mode, draft.pairs,
          state.demo.reactionSimulated["rascunho"] ?? [], "rascunho");
        pairsByPanel.set("rascunho", draft.pairs);
        bindReactionSimulation(pairsByPanel, () => void openModule("comunidade"));
      }
    });
    document.querySelector("#addReactionPair")?.addEventListener("click", () => {
      const draft = syncDraft();
      draft.pairs.push({ emoji: "", roleId: "", label: "" });
      if (state.demo.reactionEditingId && editing) editing.pairs = draft.pairs;
      void openModule("comunidade");
    });
    document.querySelectorAll<HTMLButtonElement>("[data-pair-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const draft = syncDraft();
        draft.pairs.splice(Number(btn.dataset.pairRemove), 1);
        if (!draft.pairs.length) draft.pairs.push({ emoji: "", roleId: "", label: "" });
        if (state.demo.reactionEditingId && editing) editing.pairs = draft.pairs;
        void openModule("comunidade");
      });
    });
    document.querySelectorAll<HTMLButtonElement>("[data-demo-panel-edit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.demo.reactionEditingId = btn.dataset.demoPanelEdit ?? null;
        void openModule("comunidade");
      });
    });
    document.querySelectorAll<HTMLButtonElement>("[data-demo-panel-delete]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.demo.reactionPanels = state.demo.reactionPanels
          .filter((x) => x.id !== btn.dataset.demoPanelDelete);
        if (state.demo.reactionEditingId === btn.dataset.demoPanelDelete) {
          state.demo.reactionEditingId = null;
        }
        toast(t("Painel excluído (demonstração) 🗑️"));
        void openModule("comunidade");
      });
    });
    document.querySelectorAll<HTMLButtonElement>("[data-demo-panel-publish]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const panel = state.demo.reactionPanels
          .find((x) => x.id === btn.dataset.demoPanelPublish);
        if (panel) panel.published = true;
        toast(t("Painel publicado (demonstração) 🎉"));
        void openModule("comunidade");
      });
    });
    document.querySelector("#cancelReactionEdit")?.addEventListener("click", () => {
      state.demo.reactionEditingId = null;
      void openModule("comunidade");
    });
    document.querySelector("#saveReactionPanel")?.addEventListener("click", () => {
      const draft = syncDraft();
      const errors = validateReactionRoleDraft(draft);
      const status = document.querySelector("#reactionFormStatus");
      if (errors.length) {
        if (status) status.textContent = errors.join(" ");
        toast(errors[0]);
        return;
      }
      if (editing) {
        Object.assign(editing, {
          title: draft.title, description: draft.description,
          channel: draft.channelId, mode: draft.mode as ReactionRoleMode,
          pairs: draft.pairs, published: false,
        });
        state.demo.reactionEditingId = null;
        toast(t("Painel atualizado (demonstração) ✅"));
      } else {
        state.demo.reactionPanels.push({
          id: `demo-painel-${Date.now()}`, title: draft.title,
          description: draft.description, channel: draft.channelId,
          mode: draft.mode as ReactionRoleMode, pairs: draft.pairs,
          published: false,
        });
        state.demo.reactionDraft = null;
        toast(t("Painel criado (demonstração) ✅"));
      }
      void openModule("comunidade");
    });
  }
  if (moduleId === "engajamento") {
    const config = demoJoinLeaveConfig();
    const access = joinLeaveAccess({ demo: true, canManage: true, readOnly: false });
    bindJoinLeave(config, {
      demo: true, enabled: access.enabled, reason: access.reason,
      onSaveConfig: async (cfg) => {
        state.demo.welcome = cfg.messages.entrada.content;
        toast(t("Mensagens de Entrada/Saída salvas (demonstração) ✅"));
        void openModule("engajamento");
      },
      onSaveMessage: async (kind, message) => {
        if (kind === "entrada") state.demo.welcome = message.content;
        toast(t("Mensagem salva (demonstração) ✅"));
        void openModule("engajamento");
      },
    });
  }
  if (moduleId === "suporte") {
    $("#addTicket").addEventListener("click", () => {
      const title = $<HTMLInputElement>("#ticketTitle").value.trim();
      if (!title) { toast(t("Escreva o assunto do ticket.")); return; }
      state.demo.tickets.unshift({ title, status: "Aberto" });
      void openModule("suporte");
      toast(t("Ticket aberto 🎟️"));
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

function toggleTheme(): void {
  const theme: ThemePreference = document.body.classList.contains("dark") ? "light" : "dark";
  applyTheme(theme);
  void savePreferences({ theme });
}

function applyTheme(theme: ThemePreference): void {
  // Padrão é o tema escuro do protótipo aprovado: sem preferência salva
  // (ou "system") abre escuro; o claro só entra pelo toggle/preferência.
  const dark = theme !== "light";
  currentDark = dark;
  document.body.classList.toggle("dark", dark);
  document.body.classList.toggle("light", !dark);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  const themeBtn = $("#themeBtn");
  themeBtn.innerHTML = `${dark ? SUN_ICON : MOON_ICON} <span class="theme-label" data-i18n="Tema">${esc(t("Tema"))}</span>`;
  themeBtn.setAttribute("aria-pressed", String(dark));
  themeBtn.setAttribute("aria-label", t("Alternar tema claro/escuro"));
  document.querySelectorAll<HTMLElement>("[data-theme-toggle]").forEach((btn) => {
    btn.innerHTML = `${dark ? SUN_ICON : MOON_ICON} ${esc(t("Tema"))}`;
    btn.setAttribute("aria-pressed", String(dark));
    btn.setAttribute("aria-label", t("Alternar tema claro/escuro"));
  });
}

function applyLocale(locale: LocalePreference): void {
  currentLocale = locale;
  document.querySelectorAll<HTMLElement>("[data-i18n]").forEach((el) => {
    const key = el.dataset.i18n;
    if (key) el.textContent = t(key);
  });
  document.querySelectorAll<HTMLElement>("[data-i18n-placeholder]").forEach((el) => {
    const key = el.dataset.i18nPlaceholder;
    if (key) el.setAttribute("placeholder", t(key));
  });
  document.querySelectorAll<HTMLElement>("[data-i18n-aria]").forEach((el) => {
    const key = el.dataset.i18nAria;
    if (key) el.setAttribute("aria-label", t(key));
  });
  document.querySelectorAll<HTMLElement>("[data-i18n-alt]").forEach((el) => {
    const key = el.dataset.i18nAlt;
    if (key) el.setAttribute("alt", t(key));
  });
  document.querySelectorAll<HTMLElement>("[data-i18n-content]").forEach((el) => {
    const key = el.dataset.i18nContent;
    if (key) el.setAttribute("content", t(key));
  });
  $<HTMLSelectElement>("#langSelect").value = locale;
  document.documentElement.lang = locale;
  document.title = t("Sophia — Sua comunidade no Discord, organizada com sabedoria!");
  renderHome();
  renderSideMenu();
  refreshAuthChrome();
  if (!$("#authModal").hidden && state.mode === "demo" && !state.demo.loggedIn) {
    openAuthModal(["identify", "guilds"]);
  } else if (!$("#authModal").hidden) {
    openSessionModal();
  }
  if (!$("#serverModal").hidden) chooseServer();
  if (!$("#onboardingModal").hidden) renderOnboarding();
  if (!$("#panelView").hidden && state.mode !== "loading") {
    if (state.currentExtraId) {
      openExtra(state.currentExtraId, EXTRA_LABELS[state.currentExtraId] ?? state.currentExtraId);
    } else if (state.selectedGuildId || state.mode === "demo") {
      void openModule(state.currentModule);
    }
  }
}

async function savePreferences(update: { theme?: ThemePreference; locale?: LocalePreference }): Promise<void> {
  // Cookie first-party só de apresentação: Tema/idioma persistem ao
  // recarregar também na página pública. Logado, sincroniza ainda com
  // PUT /api/frontend/state (sessão + CSRF). Nada em armazenamento local.
  persistUiPreferences();
  if (state.mode !== "auth") return;
  try {
    const saved = await api.saveState(update);
    if (state.bootstrap) state.bootstrap.preferences = saved.preferences;
  } catch (error) {
    handleApiError(error, "Não foi possível salvar a preferência.");
  }
}

async function logout(): Promise<void> {
  if (state.mode === "auth") {
    try {
      // POST /auth/logout com CSRF: revoga a sessão no servidor.
      await api.logout();
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 401)) {
        handleApiError(error, "Não foi possível sair.");
        return;
      }
      // 401: sessão já não existe no servidor; limpar localmente também.
    }
    clearSession("public");
  } else if (state.mode === "demo") {
    clearSession("demo");
  } else {
    return;
  }
  toast(t("Você saiu. Para voltar: Entrar com Discord → autorização → escolha de servidores."));
}

/* ---------------- Ligação dos controles e início ---------------- */

function bindChrome(): void {
  // Topo primeiro: menu, idioma, tema e Entrar funcionam mesmo se algum
  // controle secundário da página falhar ao ligar depois.
  document.querySelectorAll<HTMLElement>("[data-nav]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      showHome();
      const target = btn.dataset.nav ?? "inicio";
      document.querySelectorAll<HTMLElement>(".navlinks a").forEach((x) => {
        const active = x.dataset.nav === target;
        x.classList.toggle("active", active);
        if (active) x.setAttribute("aria-current", "location");
        else x.removeAttribute("aria-current");
      });
      $("#navlinks").classList.remove("open");
      $("#burgerBtn").setAttribute("aria-expanded", "false");
      window.history.replaceState(null, "", `#${target}`);
      if (target === "inicio") window.scrollTo({ top: 0, behavior: "smooth" });
      else document.getElementById(target)?.scrollIntoView({ behavior: "smooth" });
    });
  });
  $("#themeBtn").addEventListener("click", toggleTheme);
  $<HTMLSelectElement>("#langSelect").addEventListener("change", (e) => {
    const locale = (e.target as HTMLSelectElement).value as LocalePreference;
    applyLocale(locale);
    void savePreferences({ locale });
  });
  $("#loginBtn").addEventListener("click", login);
  $<HTMLInputElement>("#commandSearch").addEventListener("input", (e) => {
    renderCommands((e.target as HTMLInputElement).value);
  });
  document.querySelector("#burgerBtn")?.addEventListener("click", (e) => {
    const nav = $("#navlinks"); const open = nav.classList.toggle("open");
    (e.currentTarget as HTMLElement).setAttribute("aria-expanded", String(open));
  });
  document.querySelectorAll<HTMLElement>("[data-plan]").forEach((btn) =>
    btn.addEventListener("click", openControlPanel));
  document.querySelectorAll<HTMLElement>("[data-home-panel]").forEach((btn) => btn.addEventListener("click", openControlPanel));
  document.querySelectorAll<HTMLElement>("[data-home-target]").forEach((btn) => btn.addEventListener("click", () => document.getElementById(btn.dataset.homeTarget ?? "features")?.scrollIntoView({ behavior: "smooth" })));
  document.addEventListener("click", (e) => {
    const cmd = (e.target as HTMLElement).closest<HTMLElement>("[data-home-command]");
    if (cmd?.dataset.homeCommand) {
      const q = cmd.dataset.homeCommand.replace(/^\//, "");
      const input = $<HTMLInputElement>("#commandSearch"); input.value = q; renderCommands(q);
      document.getElementById("commands")?.scrollIntoView({ behavior: "smooth" });
      toast(`${cmd.dataset.homeCommand} — ${t("comando selecionado")}`);
      return;
    }
    const sw = (e.target as HTMLElement).closest<HTMLElement>("[data-copy-color]");
    if (sw) { const hex = sw.querySelector(".sw-hex")?.textContent ?? ""; void navigator.clipboard?.writeText(hex); toast(`${hex} ${t("copiado")}`); return; }
    const pay = (e.target as HTMLElement).closest<HTMLElement>("[data-payment]");
    if (pay?.dataset.payment) toast(`${t(pay.dataset.payment)}: ${t("disponível ao assinar no painel")}`);
  });
  document.querySelector("#ctaInviteBtn")?.addEventListener("click", invite);
  $("#panelBtn").addEventListener("click", openControlPanel);
  $("#userChip").addEventListener("click", openSessionModal);
  $("#closeAuthModal").addEventListener("click", () => closeModal("#authModal"));
  $("#logoutBtn").addEventListener("click", () => void logout());
  $("#addBtn").addEventListener("click", invite);
  $("#learnBtn").addEventListener("click", () =>
    document.getElementById("features")?.scrollIntoView({ behavior: "smooth" }));
  $("#closeServerModal").addEventListener("click", () => closeModal("#serverModal"));
  $("#closeOnboarding").addEventListener("click", () => closeModal("#onboardingModal"));
  document.addEventListener("keydown", (e) => {
    const modal = !$("#messageEditorModal").hidden ? $("#messageEditorModal")
      : !$("#authModal").hidden ? $("#authModal")
      : !$("#serverModal").hidden ? $("#serverModal")
      : !$("#onboardingModal").hidden ? $("#onboardingModal") : null;
    if (!modal) return;
    if (e.key === "Escape") {
      closeModal(`#${modal.id}`);
      return;
    }
    if (e.key !== "Tab") return;
    const focusable = [...modal.querySelectorAll<HTMLElement>(
      "button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href]",
    )].filter((el) => el.offsetParent !== null);
    if (!focusable.length) return;
    const first = focusable[0] as HTMLElement;
    const last = focusable[focusable.length - 1] as HTMLElement;
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  $("#serverList").addEventListener("click", (e) => {
    const target = e.target as HTMLElement;
    const enter = target.closest<HTMLElement>("[data-enter-guild]");
    const inviteBtn = target.closest<HTMLElement>("[data-invite-guild]");
    const fav = target.closest<HTMLElement>("[data-favorite-guild]");
    if (enter?.dataset.enterGuild) void enterGuild(enter.dataset.enterGuild);
    else if (inviteBtn) invite();
    else if (fav?.dataset.favoriteGuild) {
      void toggleFavorite(fav.dataset.favoriteGuild);
    }
  });
  document.addEventListener("click", (e) => {
    const sub = (e.target as HTMLElement).closest<HTMLElement>("[data-subfunction]");
    if (sub?.dataset.subModule && !(sub as HTMLButtonElement).disabled) {
      void openModule(sub.dataset.subModule as ModuleId, sub.dataset.subfunction ?? null);
    }
  });
  $("#sideMenu").addEventListener("click", (e) => {
    const target = e.target as HTMLElement;
    if (target.closest("[data-back-user-panel]")) { chooseServer(); return; }
    if (target.closest("[data-theme-toggle]")) { toggleTheme(); return; }
    if (target.closest("[data-session]")) { openSessionModal(); return; }
    const btn = target.closest<HTMLElement>("[data-module]");
    const extra = target.closest<HTMLElement>("[data-extra]");
    if (btn?.dataset.module && !(btn as HTMLButtonElement).disabled) {
      void openModule(btn.dataset.module as ModuleId, btn.dataset.navSub ?? null);
    } else if (extra?.dataset.extra && !(extra as HTMLButtonElement).disabled) {
      openExtra(extra.dataset.extra, EXTRA_LABELS[extra.dataset.extra] ?? extra.dataset.extra);
    }
  });
  document.addEventListener("change", (e) => {
    const select = (e.target as HTMLElement).closest<HTMLSelectElement>("#guildSelect");
    if (select) void enterGuild(select.value);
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
}

function showAuthError(message: string | null): void {
  if (!message) return;
  toast(t(message));
  $("#loginBtn").focus();
}

async function init(): Promise<void> {
  // Retorno de falha do callback OAuth (/?auth_error=...): aviso amigável
  // e URL limpa, sem JSON cru nem parâmetro preso no histórico.
  const authError = authErrorMessage(window.location.search);
  if (authError) {
    const url = new URL(window.location.href);
    url.searchParams.delete("auth_error");
    window.history.replaceState(null, "", url.toString());
  }
  const build = document.querySelector<HTMLMetaElement>('meta[name="sophia-build"]')?.content.trim();
  const buildCode = document.querySelector<HTMLElement>("#buildCode");
  if (build && buildCode) { buildCode.textContent = `· build ${build}`; buildCode.hidden = false; }
  cookiePreferences = parseUiPreferencesCookie(document.cookie);
  bindChrome();
  renderHome();
  renderSideMenu();
  applyTheme(cookiePreferences?.theme ?? "dark");
  if (cookiePreferences) applyLocale(cookiePreferences.locale);
  // Versão de referência (protótipo aprovado) navegável no DEV: ?demo=1
  // abre a demonstração sinalizada, só em memória, sem dado real e sem
  // tocar na sessão. Sem o parâmetro, vale o fluxo real (401 = público).
  if (new URLSearchParams(window.location.search).get("demo") === "1") {
    state.mode = "demo";
    state.guilds = DEMO_GUILDS;
    state.readOnly = false;
    showHome();
    return;
  }
  try {
    const bootstrap = await api.bootstrap();
    state.mode = "auth";
    state.bootstrap = bootstrap;
    state.authConfig = bootstrap.auth;
    state.guilds = bootstrap.guilds;
    state.favoriteGuildIds = normalizeFavoriteGuildIds(bootstrap.state.favorite_guild_ids);
    state.readOnly = false;
    if (cookiePreferences) {
      applyTheme(cookiePreferences.theme);
      applyLocale(cookiePreferences.locale);
      void savePreferences({
        theme: cookiePreferences.theme,
        locale: cookiePreferences.locale,
      });
    } else {
      applyTheme(bootstrap.preferences.theme);
      applyLocale(bootstrap.preferences.locale);
      persistUiPreferences();
    }
    const savedModule = bootstrap.state.current_module_id;
    if (savedModule && MODULES.some((m) => m.id === savedModule)) {
      state.currentModule = savedModule as ModuleId;
    }
    showHome();
    // Pós-autorizar (callback criou a sessão): abrir Escolha um servidor,
    // não a home pública nem demo.
    chooseServer();
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      // Back-end presente, sem sessão: página pública + login (não é demo).
      // O corpo do 401 pode sinalizar auth.configured; sem sinal, o
      // login fica fail-closed (modal amigável, sem redirect inválido).
      const payload = error.payload as {
        auth?: typeof state.authConfig;
        invite_url?: string | null;
        preferences?: { theme?: ThemePreference; locale?: LocalePreference };
      } | null;
      state.authConfig = payload?.auth ?? null;
      if (state.authConfig && payload?.invite_url !== undefined) {
        state.authConfig.invite_url = payload.invite_url;
      }
      if (!cookiePreferences && payload?.preferences?.theme) applyTheme(payload.preferences.theme);
      if (!cookiePreferences && payload?.preferences?.locale) applyLocale(payload.preferences.locale);
      state.mode = "public";
      state.readOnly = true;
      showHome();
      showAuthError(authError);
      return;
    }
    // Sem back-end alcançável (404/rede): página pública somente leitura.
    // Demonstração só com ?demo=1 explícito — nunca vazar painel demo
    // para o público por falha/ausência da API.
    state.mode = "public";
    state.readOnly = true;
    showHome();
    showAuthError(authError ?? "A Sophia está indisponível no momento. Tente de novo em instantes.");
  }
}

void init();
