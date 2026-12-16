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
