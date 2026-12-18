/**
 * Cliente da API real da Sophia (contrato em docs/backend-frontend.md).
 *
 * Regras do contrato (Dohko, PRs nº 32, nº 33 e nº 35):
 * - Tudo por `guild_id`, na API existente em `src/mabgeek_discord`
 *   (SSO Discord + CSRF + RBAC) — sem API paralela e sem token no front:
 *   a sessão é o cookie HttpOnly do back-end (`credentials: "same-origin"`).
 * - "Entrar com Discord" é só autenticação (`identify guilds`, nunca `bot`);
 *   convidar a Sophia é outro fluxo (`invite_url` do bootstrap).
 * - Toda escrita leva `X-CSRF-Token` com o `csrf_token` do bootstrap.
 * - `401` = sem sessão (mostrar página pública + login); `403` = sem
 *   permissão neste servidor — nos dois casos o front fica somente leitura
 *   e não tenta escrever. Dado não salvo é perdido: nada de sessão, estado
 *   ou formulário em `localStorage`/`sessionStorage`.
 */

import type {
  AuditEvent,
  ButtonRoleBinding,
  GuildConfig,
  GuildConfigUpdate,
  PanelChannel,
  PanelGuild,
  PanelRole,
  ReactionRolePanel,
  ReactionRolePanelUpdate,
  SsoUser,
} from "./index.js";

export type ModuleId =
  | "visao-geral"
  | "comunidade"
  | "moderacao"
  | "seguranca"
  | "suporte"
  | "conteudo"
  | "engajamento"
  | "voz"
  | "registros"
  | "conta"
  | "plano";

export interface ModuleCatalogItem {
  id: ModuleId;
  label: string;
  status: "implemented" | "not_implemented";
  /** Template com `{guild_id}` no bootstrap; já resolvido no envelope. */
  endpoint: string;
}

export interface BreadcrumbItem {
  id: string;
  label: string;
  path: string;
  current: boolean;
  guild_id?: string;
  module_id?: string;
}

export type ThemePreference = "system" | "light" | "dark";
export type LocalePreference = "pt-BR" | "en-US" | "es-ES";

export interface UserPreferences {
  theme: ThemePreference;
  locale: LocalePreference;
}

export interface PersistencePolicy {
  source: "server";
  saved_data_restored: true;
  unsaved_changes_persisted: false;
  local_draft_recovery: false;
}

export interface UserPanelState {
  selected_guild_id: string | null;
  selected_guild_available: boolean;
  /** Servidores favoritos persistidos no servidor (PR nº 35, até 100). */
  favorite_guild_ids: string[];
  current_module_id: string | null;
  breadcrumb: BreadcrumbItem[];
  preferences: UserPreferences;
  persistence: PersistencePolicy;
  created_at?: string;
  updated_at?: string;
}

export interface SessionInfo {
  persistent: true;
  rolling: true;
  rolling_ttl_seconds: number;
  issued_at?: string;
  last_seen_at?: string;
  expires_at: string;
}

export interface UserSession {
  /** Referência opaca (não é o session_id). */
  id: string;
  user_id: string;
  current: boolean;
  device_label: string;
  user_agent: string;
  /** Epoch em segundos. */
  issued_at: number;
  last_seen_at: number;
  expires_at: number;
  rolling_ttl_seconds: number;
  persistent: boolean;
}

export interface SessionsContract {
  list_url: string;
  revoke_url_template: string;
  revoke_all_url: string;
  csrf_header: string;
  active_count: number;
  current: UserSession | null;
  sessions: UserSession[];
}

export interface FrontendBootstrap {
  demo: false;
  user: SsoUser;
  csrf_token: string;
  auth: {
    /** Back-end confirma OAuth configurado; sem isso o front não redireciona. */
    configured?: boolean;
    login_url: string;
    logout_url: string;
    scopes: string[];
    csrf_header: string;
    sessions_url?: string;
    state_url?: string;
    bootstrap_url?: string;
    /** Convite público do bot (também no 401 sem sessão); null = não configurado. */
    invite_url?: string | null;
  };
  /** Contrato de sessões/dispositivos (PR nº 36), quando presente. */
  sessions?: SessionsContract;
  session: SessionInfo;
  guilds: PanelGuild[];
  invite_url: string;
  modules: ModuleCatalogItem[];
  breadcrumb: BreadcrumbItem[];
  state: UserPanelState;
  preferences: UserPreferences;
  persistence: PersistencePolicy;
}

export interface FrontendStateResponse {
  state: UserPanelState;
  breadcrumb: BreadcrumbItem[];
  preferences: UserPreferences;
  persistence: PersistencePolicy;
}

export interface FrontendStateUpdate {
  selected_guild_id?: string | null;
  /** Lista completa de favoritos; `[]` limpa. Sem persistência local. */
  favorite_guild_ids?: string[];
  current_module_id?: string | null;
  theme?: ThemePreference;
  locale?: LocalePreference;
}

/** Envelope único de `GET /api/guilds/<guild_id>/modules/<modulo>`. */
export interface ModuleEnvelope<TData> {
  guild_id: string;
  module: ModuleCatalogItem;
  demo: false;
  breadcrumb: BreadcrumbItem[];
  state: UserPanelState;
  /** `null` em módulo sem back-end (nunca dado fictício como real). */
  data: TData | null;
  reason?: string;
}

export interface VisaoGeralData {
  guild: PanelGuild;
  config: GuildConfig;
  reaction_role_panels_total: number;
  button_role_bindings_total: number;
}

export interface ComunidadeData {
  reaction_roles_enabled: boolean;
  button_roles_enabled: boolean;
  reaction_role_panels: ReactionRolePanel[];
  button_role_bindings: ButtonRoleBinding[];
  channels_endpoint: string;
  roles_endpoint: string;
  reaction_roles_endpoint: string;
}

export interface SegurancaData {
  access: string;
  sophia_present: boolean;
  csrf_required_for_writes: boolean;
  config_endpoint: string;
}

export type EngajamentoData = Pick<
  GuildConfig,
  | "welcome_enabled"
  | "welcome_channel_id"
  | "welcome_title"
  | "welcome_description"
  | "welcome_color"
  | "welcome_image_url"
  | "farewell_enabled"
  | "farewell_channel_id"
  | "farewell_title"
  | "farewell_description"
  | "farewell_color"
  | "farewell_image_url"
> & { config_endpoint: string };

export interface RegistrosData {
  events: AuditEvent[];
}

export interface ContaData {
  user: SsoUser | null;
  guild_id: string;
  guild_name: string;
}

export interface GuildCommand {
  id: string; label: string; description: string; category: string;
  usage: string; enabled: boolean;
}
export interface GuildCommands {
  guild_id: string; commands_enabled: boolean; prefix: string;
  disabled_commands: string[]; commands: GuildCommand[];
}
export interface PlanoData {
  subscription: null;
  catalog: Array<{
    id: string;
    label: string;
    price_brl: string;
    period: string;
    installments?: number;
  }>;
}

export interface ModuleDataById {
  "visao-geral": VisaoGeralData;
  comunidade: ComunidadeData;
  moderacao: null;
  seguranca: SegurancaData;
  suporte: null;
  conteudo: null;
  engajamento: EngajamentoData;
  voz: null;
  registros: RegistrosData;
  conta: ContaData;
  plano: PlanoData;
}

export const LOGIN_PATH = "/auth/discord/login";
export const LOGOUT_PATH = "/auth/logout";
export const BOOTSTRAP_PATH = "/api/frontend/bootstrap";
export const STATE_PATH = "/api/frontend/state";
export const SESSIONS_PATH = "/api/frontend/sessions";

export function modulePath(guildId: string, moduleId: ModuleId): string {
  return `/api/guilds/${encodeURIComponent(guildId)}/modules/${moduleId}`;
}

/** Erro HTTP da API (`{ "error": "<mensagem pt-BR>" }`). */
export class ApiError extends Error {
  readonly status: number;
  /** Corpo JSON do erro (ex.: auth.configured no 401 do bootstrap). */
  readonly payload: unknown;

  constructor(status: number, message: string, payload: unknown = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }

  /** 401/403: sem sessão ou sem permissão — front somente leitura. */
  get readOnly(): boolean {
    return this.status === 401 || this.status === 403;
  }
}

type FetchFn = typeof fetch;

export class SophiaApi {
  private csrfToken: string | null = null;
  private readonly fetchFn: FetchFn;

  constructor(fetchFn: FetchFn = (...args) => fetch(...args)) {
    this.fetchFn = fetchFn;
  }

  /** Guarda o CSRF da sessão (só em memória; nunca em storage). */
  setCsrfToken(token: string | null): void {
    this.csrfToken = token;
  }

  get hasCsrfToken(): boolean {
    return this.csrfToken !== null;
  }

  private async request<T>(
    path: string,
    init: { method?: string; body?: unknown } = {},
  ): Promise<T> {
    const method = init.method ?? "GET";
    const headers: Record<string, string> = { Accept: "application/json" };
    if (init.body !== undefined) headers["Content-Type"] = "application/json";
    if (method !== "GET") {
      if (!this.csrfToken) {
        // Sem CSRF da sessão não há escrita: 401/403 viram somente leitura.
        throw new ApiError(403, "Sessão sem token CSRF; somente leitura.");
      }
      headers["X-CSRF-Token"] = this.csrfToken;
    }
    const response = await this.fetchFn(path, {
      method,
      credentials: "same-origin",
      headers,
      body: init.body === undefined ? undefined : JSON.stringify(init.body),
      // Sem timeout, um bootstrap pendurado deixava o topo "morto"
      // (Entrar em wait para sempre). 8s e o front cai no fluxo público/demo.
      signal: AbortSignal.timeout(8000),
    });
    const payload: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      const message =
        payload !== null &&
        typeof payload === "object" &&
        "error" in payload &&
        typeof (payload as { error: unknown }).error === "string"
          ? (payload as { error: string }).error
          : `Erro ${response.status} ao falar com a Sophia.`;
      if (response.status === 401) this.csrfToken = null;
      throw new ApiError(response.status, message, payload);
    }
    return payload as T;
  }

  async bootstrap(): Promise<FrontendBootstrap> {
    const data = await this.request<FrontendBootstrap>(BOOTSTRAP_PATH);
    this.csrfToken = data.csrf_token;
    return data;
  }

  getState(): Promise<FrontendStateResponse> {
    return this.request<FrontendStateResponse>(STATE_PATH);
  }

  /** Salva estado/preferências no servidor; breadcrumb é gerado lá. */
  saveState(update: FrontendStateUpdate): Promise<FrontendStateResponse> {
    return this.request<FrontendStateResponse>(STATE_PATH, {
      method: "PUT",
      body: update,
    });
  }

  module<M extends ModuleId>(
    guildId: string,
    moduleId: M,
  ): Promise<ModuleEnvelope<ModuleDataById[M]>> {
    return this.request<ModuleEnvelope<ModuleDataById[M]>>(
      modulePath(guildId, moduleId),
    );
  }

  /** Config/boas-vindas do servidor (escrita com CSRF). */
  updateConfig(
    guildId: string,
    update: GuildConfigUpdate,
  ): Promise<{ config: GuildConfig }> {
    return this.request(`/api/guilds/${encodeURIComponent(guildId)}/config`, {
      method: "PUT",
      body: update,
    });
  }

  /** Catálogo real + enabled por comando neste guild_id (PR nº 39). */
  guildCommands(guildId: string): Promise<GuildCommands> {
    return this.request(`/api/guilds/${encodeURIComponent(guildId)}/commands`);
  }

  /** Toggle persistido no servidor; devolve o payload atualizado (PR nº 39). */
  updateGuildCommand(
    guildId: string, command: string, enabled: boolean,
  ): Promise<GuildCommands> {
    return this.request(`/api/guilds/${encodeURIComponent(guildId)}/commands`, {
      method: "PUT", body: { command, enabled },
    });
  }

  channels(guildId: string): Promise<{ channels: PanelChannel[] }> {
    return this.request(
      `/api/guilds/${encodeURIComponent(guildId)}/channels`,
    );
  }

  roles(guildId: string): Promise<{ roles: PanelRole[] }> {
    return this.request(`/api/guilds/${encodeURIComponent(guildId)}/roles`);
  }

  createReactionRolePanel(
    guildId: string,
    panel: ReactionRolePanelUpdate,
  ): Promise<{ reaction_role_panel: ReactionRolePanel }> {
    return this.request(
      `/api/guilds/${encodeURIComponent(guildId)}/reaction-roles`,
      { method: "POST", body: panel },
    );
  }

  updateReactionRolePanel(
    guildId: string,
    panelId: string,
    panel: ReactionRolePanelUpdate,
  ): Promise<{ reaction_role_panel: ReactionRolePanel }> {
    return this.request(
      `/api/guilds/${encodeURIComponent(guildId)}/reaction-roles/${encodeURIComponent(panelId)}`,
      { method: "PUT", body: panel },
    );
  }

  publishReactionRolePanel(
    guildId: string,
    panelId: string,
  ): Promise<{ reaction_role_panel: ReactionRolePanel }> {
    return this.request(
      `/api/guilds/${encodeURIComponent(guildId)}/reaction-roles/${encodeURIComponent(panelId)}/publish`,
      { method: "POST", body: {} },
    );
  }

  deleteReactionRolePanel(
    guildId: string, panelId: string,
  ): Promise<{ ok?: boolean }> {
    return this.request(
      `/api/guilds/${encodeURIComponent(guildId)}/reaction-roles/${encodeURIComponent(panelId)}`,
      { method: "DELETE" },
    );
  }

  /** Sessões ativas/dispositivos do usuário (PR nº 36). */
  sessions(): Promise<SessionsContract> {
    return this.request<SessionsContract>(SESSIONS_PATH);
  }

  /** Revoga uma sessão própria pela referência opaca (CSRF). */
  revokeSession(id: string): Promise<{ ok: boolean; revoked: boolean; current: boolean; id: string }> {
    return this.request(`${SESSIONS_PATH}/${encodeURIComponent(id)}`, { method: "DELETE" });
  }

  /** Encerra todas as sessões; `keepCurrent` preserva a atual (CSRF). */
  revokeAllSessions(keepCurrent: boolean): Promise<{
    ok: boolean; revoked: number; kept_current: boolean; active: number; current_revoked: boolean;
  }> {
    return this.request(`${SESSIONS_PATH}/revoke-all`, {
      method: "POST",
      body: { keep_current: keepCurrent },
    });
  }

  async logout(): Promise<void> {
    await this.request(LOGOUT_PATH, { method: "POST", body: {} });
    this.csrfToken = null;
  }
}
