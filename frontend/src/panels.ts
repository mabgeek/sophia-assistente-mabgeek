/**
 * Lógica pura dos painéis da conta (Estrelas, personalização, comunidade)
 * e do onboarding da Casa da Sophia.
 *
 * Identidade e textos próprios da Sophia, a partir das referências visuais
 * enviadas pela Rebeca — sem copiar marca, personagem ou textos de
 * terceiros. Sem back-end ainda: no modo demonstração sinalizado estas
 * funções operam só em memória; com back-end, os painéis ficam em estado
 * vazio honesto/somente leitura até existirem endpoints por guild_id.
 */

export interface ShopItem {
  id: string;
  icon: string;
  name: string;
  price: number;
  kind: "background" | "insignia" | "colecao" | "item" | "mascote";
}

export const DAILY_REWARD = 200;

export const SHOP_ITEMS: ShopItem[] = [
  { id: "bg-galaxia", icon: "🌌", name: "Background Galáxia Violeta", price: 350, kind: "background" },
  { id: "bg-biblioteca", icon: "📚", name: "Background Biblioteca da Sophia", price: 300, kind: "background" },
  { id: "ins-coruja", icon: "🦉", name: "Insígnia Coruja Sábia", price: 150, kind: "insignia" },
  { id: "ins-estrela", icon: "⭐", name: "Insígnia Primeira Estrela", price: 100, kind: "insignia" },
  { id: "col-cartas", icon: "🃏", name: "Coleção Cartas da Comunidade", price: 500, kind: "colecao" },
  { id: "item-luneta", icon: "🔭", name: "Luneta de Bolso", price: 120, kind: "item" },
  { id: "item-caneca", icon: "☕", name: "Caneca da Casa", price: 80, kind: "item" },
  { id: "mascote-coruja", icon: "🦉", name: "Mascote Corujinha", price: 600, kind: "mascote" },
];

export interface PurchaseResult {
  ok: boolean;
  balance: number;
  owned: string[];
  message: string;
}

export function buyItem(
  balance: number,
  owned: readonly string[],
  itemId: string,
): PurchaseResult {
  const item = SHOP_ITEMS.find((i) => i.id === itemId);
  if (!item) {
    return { ok: false, balance, owned: [...owned], message: "Item não encontrado." };
  }
  if (owned.includes(itemId)) {
    return { ok: false, balance, owned: [...owned], message: "Você já tem este item." };
  }
  if (balance < item.price) {
    return {
      ok: false, balance, owned: [...owned],
      message: `Estrelas insuficientes: faltam ${item.price - balance}.`,
    };
  }
  return {
    ok: true,
    balance: balance - item.price,
    owned: [...owned, itemId],
    message: `${item.name} adquirido! ✨`,
  };
}

export function claimDaily(
  balance: number,
  alreadyClaimed: boolean,
): { balance: number; claimed: boolean; message: string } {
  if (alreadyClaimed) {
    return { balance, claimed: true, message: "Recompensa de hoje já resgatada. Volte amanhã! 🌙" };
  }
  return {
    balance: balance + DAILY_REWARD,
    claimed: true,
    message: `+${DAILY_REWARD} Estrelas resgatadas! 🎁`,
  };
}

/** Pontuação determinística do par ideal (0–100), com valores editáveis. */
export function shipScore(
  first: string,
  second: string,
  overrides: Record<string, number> = {},
): number {
  const key = [first.trim().toLowerCase(), second.trim().toLowerCase()]
    .sort().join("+");
  const override = overrides[key];
  if (typeof override === "number") {
    return Math.max(0, Math.min(100, Math.round(override)));
  }
  let hash = 0;
  for (const char of key) hash = (hash * 31 + char.charCodeAt(0)) % 9973;
  return hash % 101;
}

export const NOTIFICATION_OPTIONS: Array<[string, string, string]> = [
  ["novidades", "✨", "Novidades da Sophia"],
  ["status", "🟢", "Status e manutenção"],
  ["ao-vivo", "🔴", "Lives da comunidade"],
  ["colecoes", "🧺", "Coleções e temporadas"],
  ["sorteios", "🎟️", "Sorteios"],
  ["drops", "🔥", "Drops rápidos"],
  ["bastidores", "👀", "Bastidores e prévias"],
  ["lojinha", "🛍️", "Novos itens da lojinha"],
];

export const ONBOARDING_STEPS = [
  "convite",
  "contas",
  "avisos",
  "regras",
  "boas-vindas",
] as const;
export type OnboardingStep = (typeof ONBOARDING_STEPS)[number];

/** Regras são leitura obrigatória para concluir o onboarding. */
export function onboardingCanFinish(rulesRead: boolean): boolean {
  return rulesRead;
}

export function nextOnboardingStep(step: OnboardingStep): OnboardingStep {
  const index = ONBOARDING_STEPS.indexOf(step);
  return ONBOARDING_STEPS[Math.min(index + 1, ONBOARDING_STEPS.length - 1)] ?? step;
}

/**
 * Filtro do menu por acesso real do bootstrap: sem can_manage no servidor
 * selecionado, só módulos de leitura da conta ficam visíveis. Módulo fora
 * do catálogo do back-end não aparece; status not_implemented ganha selo.
 */
export function visibleModuleIds<T extends string>(
  all: readonly T[],
  catalog: ReadonlyArray<{ id: string; status: string }> | null,
  canManage: boolean,
): Array<{ id: T; comingSoon: boolean }> {
  const readOnlyAllowed = new Set(["visao-geral", "conta", "plano"]);
  return all
    .filter((id) => canManage || readOnlyAllowed.has(id))
    .filter((id) => catalog === null || catalog.some((c) => c.id === id))
    .map((id) => ({
      id,
      comingSoon: catalog?.find((c) => c.id === id)?.status === "not_implemented",
    }));
}

/** Favoritos primeiro, preservando a ordem original dentro de cada grupo. */
export function sortFavoritesFirst<T extends { id: string }>(
  guilds: readonly T[],
  favorites: ReadonlySet<string>,
): T[] {
  return [...guilds].sort(
    (a, b) => Number(favorites.has(b.id)) - Number(favorites.has(a.id)),
  );
}

/** Limite do contrato de favoritos (docs/backend-frontend.md, PR nº 35). */
export const MAX_FAVORITE_GUILDS = 100;

/** Normaliza favoritos: só strings não vazias, sem duplicar, até o limite. */
export function normalizeFavoriteGuildIds(
  ids: readonly unknown[] | null | undefined,
): string[] {
  const seen = new Set<string>();
  const result: string[] = [];
  for (const id of ids ?? []) {
    if (typeof id !== "string" || !id || seen.has(id)) continue;
    seen.add(id);
    result.push(id);
    if (result.length >= MAX_FAVORITE_GUILDS) break;
  }
  return result;
}

/** Alterna um favorito devolvendo a lista completa para salvar no servidor. */
export function toggleFavoriteGuildId(
  current: readonly string[],
  guildId: string,
): string[] {
  const normalized = normalizeFavoriteGuildIds(current);
  return normalized.includes(guildId)
    ? normalized.filter((id) => id !== guildId)
    : normalizeFavoriteGuildIds([...normalized, guildId]);
}

/* ---------------- Sessão OAuth e Menu × Funcionalidade × Subfuncionalidade ---------------- */

/**
 * Escopos do contrato (docs/backend-frontend.md): só identify + guilds.
 * `email` aparece em referências de terceiros, mas o back-end recusa
 * qualquer outro escopo — o front nunca pede email nem bot no login.
 */
export const OAUTH_SCOPES = ["identify", "guilds"] as const;
export type OAuthScope = (typeof OAUTH_SCOPES)[number];

export const OAUTH_SCOPE_LABELS: Record<OAuthScope, string> = {
  identify: "Acessar seu nome de usuário e avatar",
  guilds: "Saber em que servidores você está e onde é administrador",
};

/** Só aceita escopos do contrato, na ordem do contrato. */
export function contractScopes(scopes: readonly string[] | null | undefined): OAuthScope[] {
  const requested = new Set(scopes ?? OAUTH_SCOPES);
  return OAUTH_SCOPES.filter((scope) => requested.has(scope));
}

export type LoginAction =
  | { kind: "oauth"; url: string; scopes: OAuthScope[] }
  | { kind: "demo-authorize"; scopes: OAuthScope[] }
  | { kind: "wait" };

/**
 * Decide o clique em "Entrar com Discord": com back-end, navega para a
 * rota same-origin que redireciona à tela oficial de autorização do
 * Discord; no protótipo estático, simula essa autorização (demo
 * sinalizado). URL externa/fora do contrato nunca é aceita.
 */
export function loginAction(
  mode: "loading" | "public" | "demo" | "auth",
  auth?: { login_url?: string; scopes?: string[] } | null,
): LoginAction {
  if (mode === "loading" || mode === "auth") return { kind: "wait" };
  const scopes = contractScopes(auth?.scopes);
  if (mode === "demo") return { kind: "demo-authorize", scopes };
  const url = auth?.login_url;
  return {
    kind: "oauth",
    url: url === "/auth/discord/login" ? url : "/auth/discord/login",
    scopes,
  };
}

export interface GuildAccess {
  profile: "Dono" | "Administrador" | "Gerenciar servidor" | "Membro";
  canManage: boolean;
  permissions: string[];
}

/** Perfil/permissões do usuário no servidor (bits do Discord, RBAC). */
export function guildAccess(guild: {
  owner: boolean;
  permissions: string;
  can_manage: boolean;
}): GuildAccess {
  let bits = 0n;
  try { bits = BigInt(guild.permissions || "0"); } catch { bits = 0n; }
  const administrator = (bits & 8n) !== 0n;
  const manageGuild = (bits & 32n) !== 0n;
  const permissions = [
    ...(guild.owner ? ["Dono do servidor"] : []),
    ...(administrator ? ["Administrador"] : []),
    ...(manageGuild ? ["Gerenciar servidor"] : []),
  ];
  return {
    profile: guild.owner ? "Dono"
      : administrator ? "Administrador"
      : manageGuild ? "Gerenciar servidor" : "Membro",
    canManage: guild.can_manage && (guild.owner || administrator || manageGuild),
    permissions: permissions.length ? permissions : ["Sem permissão de gestão"],
  };
}

export interface Subfunction {
  id: string;
  label: string;
  /** Escrita exige can_manage, módulo implementado e sessão não somente leitura. */
  write: boolean;
}

/** Subfuncionalidades por funcionalidade (menu lateral do painel). */
export const MODULE_SUBFUNCTIONS: Record<string, Subfunction[]> = {
  "visao-geral": [
    { id: "resumo", label: "Resumo do servidor", write: false },
    { id: "totais", label: "Totais de painéis e botões", write: false },
  ],
  comunidade: [
    { id: "cargos-reacao", label: "Cargos por reação", write: true },
    { id: "cargos-botao", label: "Cargos por botão", write: true },
    { id: "publicar-painel", label: "Publicar painel", write: true },
  ],
  moderacao: [
    { id: "bloqueador-convites", label: "Bloqueador de convites", write: true },
    { id: "canais-armadilha", label: "Canais armadilha", write: true },
    { id: "registro-punicoes", label: "Registro de punições", write: false },
    { id: "punicoes-avisos", label: "Punições e avisos", write: true },
    { id: "motivos-predefinidos", label: "Motivos predefinidos", write: true },
    { id: "registro-eventos", label: "Registro de eventos", write: false },
  ],
  "eventos-sophia": [
    { id: "reacoes-evento", label: "Reações do evento", write: true },
    { id: "drops-evento", label: "Drops", write: true },
    { id: "frequencia-evento", label: "Canal e frequência", write: true },
  ],
  "loja-bugigangas": [
    { id: "itens-loja", label: "Itens da loja", write: false },
    { id: "comprar-item", label: "Comprar com Sonhos", write: true },
  ],
  "alertas-sociais": [
    { id: "contas-sociais", label: "Contas conectadas", write: true },
    { id: "destino-alertas", label: "Canal de destino", write: true },
    { id: "mensagem-alerta", label: "Mensagem do alerta", write: true },
  ],
  experiencia: [
    { id: "recompensas-xp", label: "Recompensas de XP", write: true },
    { id: "bonus", label: "Bônus e multiplicadores", write: true },
    { id: "bloqueios-xp", label: "Bloqueios de canais/cargos", write: true },
    { id: "mensagem-nivel", label: "Mensagem ao subir de nível", write: true },
    { id: "resetar-xp", label: "Resetar XP", write: true },
  ],
  seguranca: [
    { id: "acesso", label: "Quem pode administrar", write: false },
    { id: "csrf", label: "Proteção CSRF", write: false },
  ],
  suporte: [
    { id: "tickets", label: "Tickets", write: false },
    { id: "abrir-ticket", label: "Abrir ticket", write: true },
  ],
  conteudo: [
    { id: "programadas", label: "Mensagens programadas", write: true },
    { id: "previa", label: "Prévia", write: false },
  ],
  engajamento: [
    { id: "boas-vindas", label: "Boas-vindas", write: true },
    { id: "despedida", label: "Despedida", write: true },
    { id: "niveis", label: "Sistema de níveis", write: true },
  ],
  voz: [
    { id: "salas", label: "Salas temporárias", write: true },
    { id: "estatisticas", label: "Estatísticas de voz", write: false },
  ],
  registros: [{ id: "auditoria", label: "Auditoria do servidor", write: false }],
  conta: [
    { id: "perfil", label: "Perfil e sessão", write: false },
    { id: "permissoes", label: "Permissões neste servidor", write: false },
  ],
  plano: [
    { id: "assinatura", label: "Assinatura", write: false },
    { id: "catalogo", label: "Planos disponíveis", write: false },
  ],
  parceiros: [{ id: "lista-parceiros", label: "Comunidades parceiras", write: false }],
  "bau-estrelas": [
    { id: "saldo-bau", label: "Saldo do baú", write: false },
    { id: "resgatar-bau", label: "Resgatar recompensa", write: true },
  ],
  "comandos-sophia": [{ id: "catalogo-comandos", label: "Catálogo de comandos", write: false }],
  "comandos-prefixo": [{ id: "prefixo", label: "Prefixo do servidor", write: true }],
  "canais-comandos": [{ id: "canais-permitidos", label: "Canais permitidos", write: true }],
  "comandos-personalizados": [
    { id: "lista-personalizados", label: "Comandos criados", write: false },
    { id: "criar-personalizado", label: "Criar comando", write: true },
  ],
  "contador-membros": [
    { id: "canal-contador", label: "Canal do contador", write: true },
    { id: "modelo-contador", label: "Modelo da mensagem", write: true },
  ],
  sugestoes: [
    { id: "lista-sugestoes", label: "Sugestões da comunidade", write: false },
    { id: "votar-sugestao", label: "Votar em sugestão", write: true },
    { id: "moderar-sugestao", label: "Aprovar ou recusar", write: true },
  ],
  enquetes: [
    { id: "lista-enquetes", label: "Enquetes ativas", write: false },
    { id: "criar-enquete", label: "Criar enquete", write: true },
    { id: "votar-enquete", label: "Votar na enquete", write: true },
  ],
  lembretes: [
    { id: "lista-lembretes", label: "Lembretes agendados", write: false },
    { id: "criar-lembrete", label: "Criar lembrete", write: true },
    { id: "aniversarios", label: "Aniversários", write: true },
  ],
  verificacao: [
    { id: "config-verificacao", label: "Verificação de novos membros", write: true },
    { id: "antirraid", label: "Proteção antirraid", write: true },
  ],
  ranking: [{ id: "ranking-xp", label: "Ranking de XP", write: false }],
};

export interface VisibleSubfunction extends Subfunction {
  enabled: boolean;
  reason: string | null;
}

/**
 * Matriz Menu × Funcionalidade × Subfuncionalidade: leitura acompanha a
 * visibilidade do módulo; escrita só com perfil de gestão no guild_id,
 * módulo implementado e fora de somente leitura (401/403). No demo
 * sinalizado, tudo interage só em memória.
 */
export function visibleSubfunctions(
  moduleId: string,
  access: { canManage: boolean; readOnly: boolean; demo: boolean; status?: string },
): VisibleSubfunction[] {
  return (MODULE_SUBFUNCTIONS[moduleId] ?? []).map((sub) => {
    if (access.demo) return { ...sub, enabled: true, reason: null };
    if (!sub.write) return { ...sub, enabled: true, reason: null };
    if (access.status === "not_implemented") {
      return { ...sub, enabled: false, reason: "Aguardando back-end" };
    }
    if (!access.canManage) {
      return { ...sub, enabled: false, reason: "Sem permissão de gestão neste servidor" };
    }
    if (access.readOnly) {
      return { ...sub, enabled: false, reason: "Somente leitura" };
    }
    return { ...sub, enabled: true, reason: null };
  });
}

/* ---------------- Painel do servidor (referência visual, identidade Sophia) ---------------- */

export interface ServerNavItem {
  id: string;
  icon: string;
  label: string;
  kind: "module" | "extra";
  moduleId?: string;
  subId?: string;
  /** Escrita exige gestão no guild_id; leitura acompanha o perfil. */
  write: boolean;
}

export interface ServerNavSection {
  title: string | null;
  items: ServerNavItem[];
}

/**
 * Navegação do painel do servidor selecionado: cabeçalho do servidor,
 * Visão geral/Premium/Auditoria/Parceiros/Baú, COMANDOS e COMUNIDADE,
 * mais a gestão restante — sem duplicar módulos já representados acima.
 * Nomes próprios da Sophia; nenhum texto/marca de terceiros.
 */
export const SERVER_PANEL_NAV: ServerNavSection[] = [
  { title: null, items: [
    { id: "visao-geral", icon: "▦", label: "Visão geral", kind: "module", moduleId: "visao-geral", write: false },
    { id: "premium-servidores", icon: "👑", label: "Premium para Servidores", kind: "module", moduleId: "plano", subId: "assinatura", write: false },
    { id: "registro-auditoria", icon: "🔭", label: "Registro de Auditoria", kind: "module", moduleId: "registros", subId: "auditoria", write: false },
    { id: "parceiros", icon: "💞", label: "Parceiros da Sophia", kind: "extra", write: false },
    { id: "bau-estrelas", icon: "⭐", label: "Baú de Estrelas", kind: "extra", write: true },
  ]},
  { title: "Comandos", items: [
    { id: "comandos-sophia", icon: "⌨️", label: "Comandos da Sophia", kind: "extra", write: false },
    { id: "comandos-prefixo", icon: "➕", label: "Comandos por Prefixo", kind: "extra", write: true },
    { id: "canais-comandos", icon: "#️⃣", label: "Canais de Comandos", kind: "extra", write: true },
    { id: "comandos-personalizados", icon: "</>", label: "Comandos Personalizados", kind: "extra", write: true },
  ]},
  { title: "Comunidade do servidor", items: [
    { id: "entrada-saida", icon: "👋", label: "Mensagens de Entrada/Saída", kind: "module", moduleId: "engajamento", subId: "boas-vindas", write: true },
    { id: "autorole", icon: "🏷️", label: "Autorole", kind: "module", moduleId: "comunidade", subId: "cargos-reacao", write: true },
    { id: "contador-membros", icon: "🔢", label: "Contador de Membros", kind: "extra", write: true },
    { id: "permissoes-servidor", icon: "🔐", label: "Permissões", kind: "module", moduleId: "seguranca", subId: "acesso", write: false },
  ]},
  { title: "Gestão", items: [
    { id: "moderacao", icon: "🛡️", label: "Moderação", kind: "module", moduleId: "moderacao", write: true },
    { id: "suporte", icon: "🎧", label: "Suporte", kind: "module", moduleId: "suporte", write: false },
    { id: "conteudo", icon: "🎨", label: "Conteúdo", kind: "module", moduleId: "conteudo", write: true },
    { id: "voz", icon: "🎙️", label: "Voz", kind: "module", moduleId: "voz", write: true },
    { id: "experiencia", icon: "🌟", label: "Experiência", kind: "extra", write: true },
    { id: "alertas-sociais", icon: "📣", label: "Alertas Sociais", kind: "extra", write: true },
    { id: "eventos-sophia", icon: "🎉", label: "Eventos da Sophia", kind: "extra", write: true },
    { id: "loja-bugigangas", icon: "🧸", label: "Loja de Bugigangas", kind: "extra", write: true },
    { id: "sugestoes", icon: "💡", label: "Sugestões", kind: "extra", write: true },
    { id: "enquetes", icon: "🗳️", label: "Enquetes", kind: "extra", write: true },
    { id: "lembretes", icon: "⏰", label: "Lembretes e Aniversários", kind: "extra", write: true },
    { id: "verificacao", icon: "✅", label: "Verificação e Antirraid", kind: "extra", write: true },
    { id: "ranking", icon: "🏆", label: "Ranking de XP", kind: "extra", write: false },
    { id: "conta", icon: "👤", label: "Conta", kind: "module", moduleId: "conta", write: false },
  ]},
];

export interface VisibleServerNavItem extends ServerNavItem {
  enabled: boolean;
  reason: string | null;
  comingSoon: boolean;
}

/**
 * Menu × Funcionalidade × Subfuncionalidade do servidor: módulo fora do
 * catálogo some; sem gestão, só leitura da conta (visao-geral/conta/plano)
 * e itens de leitura ficam habilitados; escrita sem gestão, em somente
 * leitura (401/403) ou sem back-end fica desabilitada com o motivo.
 * No demo sinalizado, tudo interage só em memória.
 */
export function visibleServerNav(
  access: { canManage: boolean; readOnly: boolean; demo: boolean },
  catalog: ReadonlyArray<{ id: string; status: string }> | null,
): Array<{ title: string | null; items: VisibleServerNavItem[] }> {
  const readOnlyModules = new Set(["visao-geral", "conta", "plano"]);
  return SERVER_PANEL_NAV.map((section) => ({
    title: section.title,
    items: section.items.flatMap((item) => {
      const catalogItem = item.moduleId
        ? catalog?.find((c) => c.id === item.moduleId)
        : undefined;
      if (!access.demo && item.moduleId && catalog !== null && !catalogItem) return [];
      const comingSoon = catalogItem?.status === "not_implemented"
        || (!access.demo && item.kind === "extra" && item.id !== "comandos-sophia");
      let enabled = true;
      let reason: string | null = null;
      if (!access.demo && item.write) {
        if (comingSoon) { enabled = false; reason = "Aguardando back-end"; }
        else if (!access.canManage) { enabled = false; reason = "Sem permissão de gestão neste servidor"; }
        else if (access.readOnly) { enabled = false; reason = "Somente leitura"; }
      }
      if (!access.demo && !access.canManage && item.moduleId
          && !readOnlyModules.has(item.moduleId) && item.write) {
        enabled = false;
        reason = reason ?? "Sem permissão de gestão neste servidor";
      }
      return [{ ...item, enabled, reason, comingSoon }];
    }),
  })).filter((section) => section.items.length > 0);
}

/** Iniciais do servidor para o cabeçalho quando não há ícone. */
export function guildInitials(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (!words.length) return "🦉";
  return words.slice(0, 2).map((w) => [...w][0]?.toUpperCase() ?? "").join("");
}

/* ---------------- Premium para Servidores ---------------- */

export type BillingCycle = "mensal" | "anual";

export interface PremiumPlan {
  id: "basico" | "completo";
  label: string;
  monthlyBrl: number;
  recommended: boolean;
}

/**
 * Valores vigentes (correção da Rebeca em 2026-12-16, substituindo o
 * aprovado anterior de R$ 29,90/mês ou 12× R$ 25,90): Básico
 * R$ 34,99/mês e Completo R$ 59,99/mês; anual com -20% calculado.
 */
export const PREMIUM_PLANS: PremiumPlan[] = [
  { id: "basico", label: "Básico", monthlyBrl: 34.99, recommended: false },
  { id: "completo", label: "Completo", monthlyBrl: 59.99, recommended: true },
];

export const ANNUAL_DISCOUNT = 0.2;

const round2 = (v: number) => Math.round(v * 100) / 100;

/** Preço por mês no ciclo; anual = mensal × 0,8 (ex.: 59,99 → 47,99). */
export function planMonthlyPrice(plan: PremiumPlan, cycle: BillingCycle): number {
  return cycle === "anual" ? round2(plan.monthlyBrl * (1 - ANNUAL_DISCOUNT)) : plan.monthlyBrl;
}

/** Total cobrado no ano (mensal × 12 × 0,8). */
export function planAnnualTotal(plan: PremiumPlan): number {
  return round2(plan.monthlyBrl * 12 * (1 - ANNUAL_DISCOUNT));
}

export function formatBrl(value: number): string {
  return value.toFixed(2).replace(".", ",");
}

/** Tabela Recurso × Grátis/Básico/Completo (identidade Sophia). */
export const PREMIUM_COMPARISON: Array<{
  feature: string; gratis: string; basico: string; completo: string;
}> = [
  { feature: "Canais sociais conectados", gratis: "1", basico: "5", completo: "Ilimitado" },
  { feature: "Acompanhamentos da Twitch", gratis: "1", basico: "10", completo: "Ilimitado" },
  { feature: "Contadores de membros", gratis: "1", basico: "5", completo: "Ilimitado" },
  { feature: "Badge Premium no perfil", gratis: "—", basico: "✅", completo: "✅" },
  { feature: "Cargos de Level Up", gratis: "5", basico: "25", completo: "Ilimitado" },
  { feature: "Comandos personalizados", gratis: "5", basico: "50", completo: "Ilimitado" },
  { feature: "Multiplicador da recompensa diária", gratis: "1×", basico: "1,5×", completo: "2×" },
  { feature: "Drops de Estrelas", gratis: "—", basico: "✅", completo: "✅" },
  { feature: "Dias sem taxas na lojinha", gratis: "—", basico: "7 dias/mês", completo: "30 dias/mês" },
];

export const PAYMENT_METHODS = ["Pix", "Cartão de crédito", "Cartão de débito", "Boleto"] as const;

/* ---------------- Auditoria, comandos, comunidade, moderação, experiência ---------------- */

export interface AuditRow {
  id: string; occurred_at: string; actor_name: string; action: string;
  target: string; module: string; details: Record<string, unknown>;
}

export function auditModuleOf(action: string): string {
  return action.split(/[._]/)[0] || "geral";
}

export function filterAudit(rows: AuditRow[], query: string, module: string): AuditRow[] {
  const q = query.trim().toLowerCase();
  return rows.filter((r) =>
    (module === "todos" || r.module === module)
    && (!q || [r.actor_name, r.action, r.target].join(" ").toLowerCase().includes(q)));
}

export function auditCsv(rows: AuditRow[]): string {
  const cell = (v: string) => `"${v.replaceAll('"', '""')}"`;
  return ["data,quem,acao,alvo,modulo",
    ...rows.map((r) => [r.occurred_at, r.actor_name, r.action, r.target, r.module].map(cell).join(",")),
  ].join("\n");
}

export type CatalogCommandKind = "slash" | "context-user" | "context-message";

export interface CatalogCommand {
  /** Nome exibido: "/sophia info" ou, em menu de contexto, "Ver avatar". */
  name: string;
  description: string;
  category: string;
  /** Sinônimos sem prefixo; a tela junta o prefixo do servidor (ex.: s!). */
  synonyms: string[];
  /** Disponível também na Sophia de Bolso (comandos no privado). */
  pocket: boolean;
  kind: CatalogCommandKind;
}

/** Atalhos de categoria do catálogo, na ordem da tela. */
export const COMMAND_CATEGORIES = [
  "Discord", "Moderação", "Diversão", "Comunidade", "Suporte", "Conteúdo",
  "Experiência", "Geral", "Menus de contexto",
] as const;

const slash = (
  name: string, description: string, category: string,
  synonyms: string[] = [], pocket = false,
): CatalogCommand => ({ name, description, category, synonyms, pocket, kind: "slash" });

const contextMenu = (
  name: string, kind: "context-user" | "context-message",
): CatalogCommand => ({
  name,
  description: kind === "context-user"
    ? "Ação do menu de contexto de um usuário."
    : "Ação do menu de contexto de uma mensagem.",
  category: "Menus de contexto", synonyms: [], pocket: true, kind,
});

/**
 * Catálogo detalhado dos Comandos da Sophia (referências da Rebeca em
 * 2026-12-16, identidade própria): cards com slash, descrição, sinônimos
 * por prefixo, selo Sophia de Bolso e toggle por servidor. É catálogo do
 * produto — ativar/desativar por guild_id aguarda endpoint do back-end;
 * no demo sinalizado, o toggle muda só em memória.
 */
export const COMMAND_CATALOG: CatalogCommand[] = [
  // Discord — a própria Sophia
  slash("/sophia info", "Mostra informações sobre a Sophia e esta instância.", "Discord",
    ["sophia info", "botinfo"], true),
  slash("/sophia ping", "Mostra a latência da Sophia até o Discord.", "Discord",
    ["sophia ping", "ping"], true),
  slash("/sophia clusters", "Mostra os clusters e réplicas que atendem a Sophia.", "Discord",
    ["sophia clusters", "ping clusters"], true),
  slash("/sophia nerd", "Estatísticas técnicas da instância atual da Sophia.", "Discord",
    ["sophia nerd", "botinfo extended"], true),
  slash("/sophia apelo", "Envia um apelo para pedir uma segunda chance após um banimento.", "Discord",
    ["sophia apelo", "apelo", "appeal"], true),
  slash("/sophia convidar", "Envia o convite para adicionar a Sophia a outros servidores.", "Discord",
    ["sophia convidar", "invite", "convidar", "convidarbot", "invitebot", "convite"], true),
  // Discord — webhooks
  slash("/webhook enviar simples", "Envia uma mensagem simples através de um webhook.", "Discord",
    ["webhook enviar simples"]),
  slash("/webhook enviar json", "Envia uma mensagem em formato JSON através de um webhook.", "Discord",
    ["webhook enviar json"]),
  slash("/webhook repostar", "Reposta o conteúdo de uma mensagem existente através de um webhook.", "Discord",
    ["webhook enviar repostar"]),
  slash("/webhook editar json", "Edita, em JSON, uma mensagem já enviada por webhook.", "Discord",
    ["webhook editar json"]),
  // Discord — usuário
  slash("/user avatar", "Mostra o avatar do seu perfil ou do perfil de outro usuário.", "Discord",
    ["user avatar", "avatar"], true),
  slash("/user banner", "Mostra o banner do seu perfil ou do perfil de outro usuário.", "Discord",
    ["user banner", "banner"], true),
  slash("/user info", "Mostra as informações da sua conta ou da conta de outro usuário.", "Discord",
    ["user info", "userinfo", "memberinfo"], true),
  // Discord — expressões do servidor
  slash("/expressions sticker add", "Adiciona uma figurinha ao servidor.", "Discord",
    ["expressions sticker add", "addsticker", "adicionarfigurinha"]),
  slash("/expressions sticker remove", "Remove uma figurinha do servidor.", "Discord",
    ["expressions sticker remove", "removesticker", "removerfigurinha"]),
  slash("/expressions emoji add", "Adiciona um emoji ao servidor.", "Discord",
    ["expressions emoji add", "addemoji", "adicionaremoji"]),
  slash("/expressions emoji remove", "Remove um emoji do servidor.", "Discord",
    ["expressions emoji remove", "removeemoji", "removeremoji", "delemoji"]),
  // Discord — servidor, emoji e convite
  slash("/servidor icone", "Mostra o ícone do servidor.", "Discord",
    ["servidor icone", "servericon", "guildicon"]),
  slash("/servidor banner", "Mostra o banner do servidor.", "Discord",
    ["servidor banner", "serverbanner", "guildbanner"]),
  slash("/servidor splash", "Mostra o fundo de convites do servidor.", "Discord",
    ["servidor splash", "serversplash"]),
  slash("/servidor info", "Mostra informações do servidor.", "Discord",
    ["servidor info", "serverinfo", "guildinfo"]),
  slash("/servidor cargo info", "Mostra informações de um cargo do servidor.", "Discord",
    ["servidor cargo info", "roleinfo"]),
  slash("/servidor canal info", "Mostra informações de um canal do servidor.", "Discord",
    ["servidor canal info", "channelinfo"]),
  slash("/emoji info", "Mostra as informações de um emoji.", "Discord",
    ["emoji info", "emojiinfo", "emoji"]),
  slash("/convite info", "Mostra informações sobre um convite do servidor.", "Discord",
    ["convite info", "inviteinfo"]),
  // Discord — mensagens salvas e avisos
  slash("/verificarmensagem url", "Verifica uma mensagem previamente salva pela Sophia a partir da URL.", "Discord",
    ["verificarmensagem url"], true),
  slash("/verificarmensagem arquivo", "Verifica uma mensagem previamente salva pela Sophia a partir de um arquivo.", "Discord",
    ["verificarmensagem arquivo"], true),
  slash("/notificarmensagem", "Avisa você no privado quando uma mensagem for enviada em um canal específico.", "Discord",
    ["notificarmensagem"]),
  // Moderação — comandos para facilitar a vida da equipe moderadora
  slash("/baninfo", "Mostra as informações do banimento de um usuário.", "Moderação",
    ["baninfo", "checkban", "infoban"]),
  slash("/painel", "Receba o link para configurar o seu servidor.", "Moderação",
    ["painel", "configurar", "config"], true),
  slash("/limpar", "Escolha um número de 1 a 1.000 mensagens para limpar, de pessoas específicas ou não.", "Moderação",
    ["limpar", "clean", "clear"]),
  slash("/modlog", "Veja o histórico de punições de um usuário.", "Moderação",
    ["modlog"]),
  slash("/ban", "Bane usuários do seu servidor.", "Moderação",
    ["ban", "banir", "hackban", "forceban"]),
  slash("/kick", "Expulsa usuários do seu servidor.", "Moderação",
    ["kick", "expulsar", "kickar"]),
  slash("/warn", "Avisa usuários do seu servidor.", "Moderação",
    ["warn", "aviso", "avisar"]),
  slash("/mute", "Silencia usuários do seu servidor.", "Moderação",
    ["mute", "mutar", "silenciar"]),
  slash("/unban", "Desbane usuários do seu servidor.", "Moderação",
    ["unban", "desbanir"]),
  slash("/unmute", "Remove o silenciamento de usuários do seu servidor.", "Moderação",
    ["unmute", "desmutar", "desilenciar"]),
  slash("/unwarn", "Remove avisos de um usuário do seu servidor.", "Moderação",
    ["unwarn", "desavisar"]),
  slash("/warnlist", "Veja a lista de avisos de um usuário do seu servidor.", "Moderação",
    ["warnlist", "punishmentlist", "listadeavisos", "infractions", "warns"]),
  slash("/lock", "Tranca um canal para que outras pessoas não possam falar nele.", "Moderação",
    ["lock", "trancar", "fechar"]),
  // Diversão — jogos, sorteios de brincadeira e textos divertidos
  slash("/evento entrar", "Entra no evento ativo da Sophia neste servidor.", "Diversão",
    ["evento entrar", "entrarevento"]),
  slash("/evento stats", "Mostra suas estatísticas no evento ativo.", "Diversão",
    ["evento stats", "eventostats"]),
  slash("/evento inventario", "Mostra os itens do seu inventário do evento.", "Diversão",
    ["evento inventario", "evento inventário", "inventario"]),
  slash("/evento rank", "Mostra o ranking do evento ativo.", "Diversão",
    ["evento rank", "eventorank"]),
  slash("/evento sair", "Sai do evento ativo da Sophia.", "Diversão",
    ["evento sair", "sairevento"]),
  slash("/evento boost", "Usa um impulso para ganhar vantagem no evento.", "Diversão",
    ["evento boost", "boost"]),
  slash("/dancadascadeiras", "Começa uma partida de dança das cadeiras no canal.", "Diversão",
    ["dancadascadeiras", "dançadascadeiras", "cadeiras"]),
  slash("/ship", "Calcula a compatibilidade de um casal com porcentagem editável no painel.", "Diversão",
    ["ship", "casal"], true),
  slash("/rolar", "Rola dados e mostra o resultado.", "Diversão",
    ["rolar", "dado", "dados", "roll"], true),
  slash("/girarmoeda", "Gira uma moeda: cara ou coroa.", "Diversão",
    ["girarmoeda", "moeda", "coinflip"], true),
  slash("/oraculo", "Faça uma pergunta e receba a resposta do oráculo da Sophia.", "Diversão",
    ["oraculo", "oráculo", "8ball"], true),
  slash("/cancelar", "Cancela a partida ou o evento em andamento neste canal.", "Diversão",
    ["cancelar", "cancel"]),
  slash("/jogosvorazes", "Simula uma arena de sobrevivência com os participantes do canal.", "Diversão",
    ["jogosvorazes", "arena"]),
  slash("/invocar", "Invoca um personagem ou criatura para a brincadeira do canal.", "Diversão",
    ["invocar", "summon"]),
  slash("/jankenpon", "Jogue pedra, papel e tesoura contra a Sophia.", "Diversão",
    ["jankenpon", "pedrapapeltesoura", "ppt"], true),
  slash("/avaliar waifu", "Avalia uma waifu com nota e comentário da Sophia.", "Diversão",
    ["avaliar waifu", "waifu"], true),
  slash("/avaliar husbando", "Avalia um husbando com nota e comentário da Sophia.", "Diversão",
    ["avaliar husbando", "husbando"], true),
  slash("/texto maiusculo", "Transforma o texto em MAIÚSCULAS.", "Diversão",
    ["texto maiusculo", "texto maiúsculo", "maiusculo"], true),
  slash("/texto minusculo", "Transforma o texto em minúsculas.", "Diversão",
    ["texto minusculo", "texto minúsculo", "minusculo"], true),
  slash("/texto zombar", "Reescreve o texto em tom de zombaria alternando as letras.", "Diversão",
    ["texto zombar", "zombar", "mock"], true),
  slash("/texto qualidade", "Mede a qualidade do texto com uma nota divertida.", "Diversão",
    ["texto qualidade", "qualidade"], true),
  // Menus de contexto (usuário e mensagem)
  contextMenu("Ver avatar", "context-user"),
  contextMenu("Ver informações", "context-user"),
  contextMenu("Ver perfil", "context-user"),
  contextMenu("Ver figurinha da mensagem", "context-message"),
  contextMenu("Salvar Mensagem (Enviar Aqui)", "context-message"),
  contextMenu("Salvar Mensagem (Enviar na DM)", "context-message"),
  contextMenu("Transformar Menções em IDs", "context-message"),
  // Catálogo já existente do painel
  slash("/cargo", "Mostra e gerencia os cargos do membro", "Comunidade", ["cargo"]),
  slash("/boas-vindas", "Configura a mensagem de boas-vindas", "Comunidade", ["boas-vindas"]),
  slash("/ticket", "Abre um ticket de suporte", "Suporte", ["ticket"]),
  slash("/anuncio", "Publica um anúncio formatado", "Conteúdo", ["anuncio"]),
  slash("/nivel", "Mostra o nível e o XP do membro", "Experiência", ["nivel", "rank"]),
  slash("/ranking", "Ranking de XP do servidor", "Experiência", ["ranking"]),
  slash("/ajuda", "Lista todos os comandos da Sophia", "Geral", ["ajuda", "help"], true),
];

const normalizeSearch = (value: string): string =>
  value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

/** Busca por nome, descrição, categoria e sinônimos (sem acento/caixa). */
export function filterCommands(query: string, category: string): CatalogCommand[] {
  const q = normalizeSearch(query.trim());
  return COMMAND_CATALOG.filter((c) =>
    (category === "Todas" || c.category === category)
    && (!q || normalizeSearch(
      `${c.name} ${c.description} ${c.category} ${c.synonyms.join(" ")}`,
    ).includes(q)));
}

/** Agrupa por categoria na ordem dos atalhos, omitindo categorias vazias. */
export function groupCommandsByCategory(
  commands: CatalogCommand[],
): Array<{ category: string; commands: CatalogCommand[] }> {
  return COMMAND_CATEGORIES
    .map((category) => ({
      category,
      commands: commands.filter((c) => c.category === category),
    }))
    .filter((group) => group.commands.length > 0);
}

/** Sinônimos exibidos com o prefixo vigente do servidor (ex.: s!ping). */
export function commandSynonymsWithPrefix(
  command: CatalogCommand, prefix: string,
): string[] {
  const clean = prefix.trim() || "s!";
  return command.synonyms.map((synonym) => `${clean}${synonym}`);
}

/** Chave do toggle por servidor: desativar num guild_id não afeta outro. */
export function commandToggleKey(guildId: string | null, name: string): string {
  return `${guildId ?? "sem-servidor"}:${name}`;
}

export interface CommandToggleAccess { enabled: boolean; reason: string | null }

/**
 * RBAC do toggle: no demo sinalizado interage em memória; com back-end,
 * escrita exige gestão no guild_id e sessão fora de somente leitura
 * (401/403), e mesmo assim aguarda endpoint — catálogo somente leitura,
 * sem inventar rota.
 */
export function commandToggleAccess(access: {
  demo: boolean; canManage: boolean; readOnly: boolean;
}): CommandToggleAccess {
  if (access.demo) return { enabled: true, reason: null };
  if (!access.canManage) {
    return { enabled: false, reason: "Sem permissão de gestão neste servidor" };
  }
  if (access.readOnly) return { enabled: false, reason: "Somente leitura" };
  return {
    enabled: false,
    reason: "Ativar/desativar comandos aguarda endpoint; catálogo somente leitura.",
  };
}

/** Limites por plano (tabela Premium); null = ilimitado. */
export const PLAN_LIMITS = {
  gratis: { customCommands: 5, memberCounters: 1, levelRoles: 5 },
  basico: { customCommands: 50, memberCounters: 5, levelRoles: 25 },
  completo: { customCommands: null, memberCounters: null, levelRoles: null },
} as const;

export function withinPlanLimit(current: number, limit: number | null): boolean {
  return limit === null || current < limit;
}

/** Matriz perfil × funcionalidade (leitura; escrita segue RBAC do servidor). */
export const PERMISSION_MATRIX: Array<{
  feature: string; dono: boolean; admin: boolean; moderador: boolean; membro: boolean;
}> = [
  { feature: "Visão geral e conta", dono: true, admin: true, moderador: true, membro: true },
  { feature: "Comandos e prefixo", dono: true, admin: true, moderador: false, membro: false },
  { feature: "Comunidade (entrada/saída, autorole)", dono: true, admin: true, moderador: false, membro: false },
  { feature: "Moderação e punições", dono: true, admin: true, moderador: true, membro: false },
  { feature: "Registro de Auditoria", dono: true, admin: true, moderador: true, membro: false },
  { feature: "Experiência e níveis", dono: true, admin: true, moderador: false, membro: false },
  { feature: "Premium e cobrança", dono: true, admin: false, moderador: false, membro: false },
  { feature: "Permissões e sessões", dono: true, admin: true, moderador: false, membro: false },
];

export const MODERATION_PANELS = [
  { id: "bloqueador-convites", icon: "🚫", label: "Bloqueador de convites" },
  { id: "canais-armadilha", icon: "🪤", label: "Canais armadilha" },
  { id: "registro-punicoes", icon: "📕", label: "Registro de punições" },
  { id: "punicoes-avisos", icon: "⚠️", label: "Punições e avisos" },
  { id: "motivos-predefinidos", icon: "📝", label: "Motivos predefinidos" },
  { id: "registro-eventos", icon: "🧾", label: "Registro de eventos" },
] as const;

/** Identidade exibida do usuário logado (bootstrap) ou do demo sinalizado. */
export interface UserIdentity {
  displayName: string;
  username: string;
  handle: string;
  avatarUrl: string | null;
  initials: string;
  demo: boolean;
}

export const DEMO_USER_IDENTITY: UserIdentity = {
  displayName: "Você",
  username: "voce#0001",
  handle: "@voce#0001",
  avatarUrl: null,
  initials: "V",
  demo: true,
};

export function userIdentity(
  user: { display_name?: string | null; global_name?: string | null; username?: string | null; avatar_url?: string | null } | null | undefined,
  demo: boolean,
): UserIdentity {
  if (!user || demo) return DEMO_USER_IDENTITY;
  const displayName = (user.display_name || user.global_name || user.username || "Usuário").trim();
  const username = (user.username || "").trim();
  const initials = displayName.split(/\s+/).filter(Boolean).slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "").join("") || "U";
  return {
    displayName,
    username,
    handle: username ? `@${username}` : "",
    avatarUrl: user.avatar_url || null,
    initials,
    demo: false,
  };
}

/* ---------------- Mapa das 35 funcionalidades (telas) ---------------- */
/**
 * Mapa de trabalho das 35 funcionalidades do MVP a partir dos módulos e
 * seções já especificados. A lista oficial das 35 ainda precisa ser
 * anexada/validada pelo time; este mapa não a substitui.
 */
export const MVP_FEATURES: Array<{ name: string; screen: string; backend: string }> = [
  ["Boas-vindas", "engajamento", "parcial"], ["Despedida", "engajamento", "parcial"],
  ["Autorole", "comunidade", "pendente"], ["Cargos por reação", "comunidade", "parcial"],
  ["Cargos por botão", "comunidade", "parcial"], ["Contador de membros", "contador-membros", "pendente"],
  ["Permissões/RBAC", "seguranca", "pronto"], ["Bloqueador de convites", "moderacao", "pendente"],
  ["Antispam, links e palavras", "moderacao", "pendente"], ["Canais armadilha", "moderacao", "pendente"],
  ["Punições e avisos", "moderacao", "pendente"], ["Motivos predefinidos", "moderacao", "pendente"],
  ["Auditoria e registros", "registros", "parcial"], ["Verificação e antirraid", "verificacao", "pendente"],
  ["Tickets de suporte", "suporte", "pendente"], ["Mensagens programadas", "conteudo", "pendente"],
  ["Sugestões", "sugestoes", "pendente"], ["Enquetes", "enquetes", "pendente"],
  ["Lembretes e aniversários", "lembretes", "pendente"], ["XP por mensagens", "experiencia", "pendente"],
  ["XP em call", "experiencia", "pendente"], ["Ranking de XP", "ranking", "pendente"],
  ["Recompensas por nível", "experiencia", "pendente"], ["Alertas sociais", "alertas-sociais", "pendente"],
  ["Catálogo de comandos", "comandos-sophia", "parcial"], ["Comandos por prefixo", "comandos-prefixo", "pendente"],
  ["Canais de comandos", "canais-comandos", "pendente"], ["Comandos personalizados", "comandos-personalizados", "pendente"],
  ["Eventos e drops", "eventos-sophia", "pendente"], ["Loja e economia", "loja-bugigangas", "pendente"],
  ["Premium do servidor", "plano", "parcial"], ["Parceiros e Baú de Estrelas", "parceiros", "pendente"],
  ["Conta, dispositivos e sessões", "conta", "parcial"], ["Voz temporária e estatísticas", "voz", "pendente"],
  ["Personalização de perfil", "conta", "pendente"],
].map(([name, screen, backend]) => ({ name: name as string, screen: screen as string, backend: backend as string }));

export function pollPercent(votes: number, total: number): number {
  if (!Number.isFinite(votes) || !Number.isFinite(total) || total <= 0) return 0;
  return Math.round((Math.max(0, votes) / total) * 100);
}

export function voteSuggestion<T extends { votes: number; voted: boolean }>(item: T): T {
  return { ...item, voted: !item.voted, votes: Math.max(0, item.votes + (item.voted ? -1 : 1)) };
}

export function validReminder(title: string, when: string): boolean {
  return title.trim().length >= 3 && /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(when.trim());
}
