/**
 * Front-end TypeScript da Sophia — Assistente Mab Geek (Projeto 001, versão 0.1.0).
 * Tipos espelhando a saída JSON da CLI Python (mabgeek_discord). */

export interface Guild {
  id: string;
  name: string;
}

export interface Channel {
  id: string;
  name: string;
  type: number;
  guild_id: string | null;
}

export interface Attachment {
  id: string;
  filename: string;
  url: string;
  size: number;
  content_type: string | null;
}

export interface Message {
  id: string;
  channel_id: string;
  author: string;
  content: string;
  timestamp: string;
  attachments: Attachment[];
}

/** Formata uma mensagem para exibição: [data] autor: texto [anexos]. */
export function formatMessage(message: Message): string {
  const when = message.timestamp.slice(0, 16).replace("T", " ");
  const files = message.attachments.map((a) => a.filename).join(", ");
  const suffix = files ? ` [anexos: ${files}]` : "";
  return `[${when}] ${message.author}: ${message.content}${suffix}`;
}

/** Formata um canal como "#nome (id)". */
export function formatChannel(channel: Channel): string {
  return `#${channel.name} (${channel.id})`;
}

/** Usuário autenticado via SSO com Discord (GET /auth/me do back-end). */
export interface SsoUser {
  id: string;
  username: string;
  global_name: string | null;
  display_name: string;
  avatar_url: string | null;
}

export interface SsoMeResponse {
  user: SsoUser;
}

/** Rota do back-end que inicia o login OAuth2 no Discord. */
export const DISCORD_LOGIN_PATH = "/auth/discord/login";
export const DISCORD_LOGOUT_PATH = "/auth/logout";
export const SSO_ME_PATH = "/auth/me";

/** Formata o usuário logado como "Nome (@username)". */
export function formatSsoUser(user: SsoUser): string {
  return `${user.display_name} (@${user.username})`;
}

/** MVP somente leitura: entrada do manifest de arquivos organizados. */
export interface ArchiveEntry {
  guild_id: string;
  guild_name: string;
  channel_id: string;
  channel_name: string;
  message_id: string;
  attachment_id: string;
  filename: string;
  path: string;
  size: number;
  sha256: string;
  timestamp: string;
  author: string;
}

export interface ArchiveManifest {
  generated_at: string;
  total: number;
  entries: ArchiveEntry[];
}

/** Resume o manifest do MVP para exibição no painel. */
export function formatManifestSummary(manifest: ArchiveManifest): string {
  return `${manifest.total} arquivo(s) organizados até ${manifest.generated_at.slice(0, 16).replace("T", " ")}`;
}

/** Multi-servidor: preferências da Sophia num servidor (guild_configs.json). */
export interface GuildConfig {
  guild_id: number;
  guild_name: string;
  prefix: string;
  commands_enabled: boolean;
  mention_reply_enabled: boolean;
  button_roles_enabled: boolean;
  reaction_roles_enabled: boolean;
  welcome_enabled: boolean;
  mention_message: string;
  /** Canal do embed de boas-vindas (null = não postar). */
  welcome_channel_id: number | null;
  welcome_title: string;
  welcome_description: string;
  welcome_color: number;
  welcome_image_url: string;
  farewell_enabled: boolean;
  /** Canal do embed de despedida (null = não postar). */
  farewell_channel_id: number | null;
  farewell_title: string;
  farewell_description: string;
  farewell_color: number;
  farewell_image_url: string;
  active: boolean;
}

/** Resposta do comando CLI `invite-url` (link público, sem segredo). */
export interface InviteUrlResponse {
  invite_url: string;
  client_id: string;
  scopes: string[];
  permissions: number;
  permission_names: string[];
}

/** Resume a configuração de um servidor para exibição no painel. */
export function formatGuildConfigSummary(config: GuildConfig): string {
  const state = config.active ? "ativa" : "inativa";
  const name = config.guild_name || String(config.guild_id);
  return `${name}: Sophia ${state}, prefixo "${config.prefix}"`;
}

/** Painel de administração: servidor administrável do usuário logado. */
export interface PanelGuild {
  id: string;
  name: string;
  icon_url: string | null;
  owner: boolean;
  permissions: string;
  can_manage: boolean;
  sophia_present: boolean;
  config: GuildConfig | null;
}

export interface PanelGuildsResponse {
  guilds: PanelGuild[];
  invite_url: string;
}

export interface PanelMeResponse {
  user: SsoUser;
  /** Membro do time autorizado à visão privada (SOPHIA_ADMIN_USER_IDS). */
  is_admin: boolean;
  csrf_token: string;
  invite_url: string;
}

/** Botão de cargo editável no painel (role_id como texto: snowflake). */
export interface ButtonRoleBinding {
  custom_id: string;
  slug: string;
  role_id: string;
  label: string;
  guild_id: string | null;
}

export interface PanelGuildDetail {
  guild: PanelGuild;
  config: GuildConfig;
  button_role_bindings: ButtonRoleBinding[];
  reaction_role_panels: ReactionRolePanel[];
  /** Presença global do bot (ambiente), igual para todos os servidores. */
  presence: string;
}

/** Campos editáveis da configuração de um servidor (PUT .../config). */
export interface GuildConfigUpdate {
  prefix?: string;
  mention_message?: string;
  commands_enabled?: boolean;
  mention_reply_enabled?: boolean;
  button_roles_enabled?: boolean;
  reaction_roles_enabled?: boolean;
  welcome_enabled?: boolean;
  /** ID do canal como texto (snowflake) ou null para não postar. */
  welcome_channel_id?: string | null;
  welcome_title?: string;
  welcome_description?: string;
  /** Cor como inteiro ou "#RRGGBB". */
  welcome_color?: number | string;
  welcome_image_url?: string;
  farewell_enabled?: boolean;
  farewell_channel_id?: string | null;
  farewell_title?: string;
  farewell_description?: string;
  farewell_color?: number | string;
  farewell_image_url?: string;
}

export const PANEL_ME_PATH = "/api/me";
export const PANEL_GUILDS_PATH = "/api/guilds";

/** Resume um servidor do painel: presença da Sophia + prefixo. */
export function formatPanelGuildSummary(guild: PanelGuild): string {
  if (!guild.sophia_present || !guild.config) {
    return `${guild.name}: Sophia ainda não está neste servidor`;
  }
  return `${guild.name}: Sophia presente, prefixo "${guild.config.prefix}"`;
}

/** Cargos por reação (estilo Carl-bot): modos de painel. */
export type ReactionRoleMode =
  | "normal"
  | "unique"
  | "binding"
  | "verify"
  | "drop"
  | "reversed";

/** Par emoji → cargo (IDs como texto: snowflake não cabe em JS number). */
export interface ReactionRolePair {
  emoji: string;
  emoji_key: string;
  emoji_name: string;
  emoji_id: string | null;
  animated: boolean;
  role_id: string;
  label: string;
}

/** Painel de cargos por reação de um servidor. */
export interface ReactionRolePanel {
  id: string;
  guild_id: string;
  channel_id: string;
  message_id: string | null;
  title: string;
  description: string;
  mode: ReactionRoleMode;
  pairs: ReactionRolePair[];
}

/** Corpo de criação/edição de painel (POST/PUT .../reaction-roles). */
export interface ReactionRolePanelUpdate {
  channel_id: string;
  message_id?: string | null;
  title?: string;
  description?: string;
  mode: ReactionRoleMode;
  pairs: Array<{ emoji: string; role_id: string; label?: string }>;
}

/** Canal de texto/anúncios para publicar um painel (GET .../channels). */
export interface PanelChannel {
  id: string;
  name: string;
  type: number;
}

/** Cargo do servidor para escolher nos pares (GET .../roles). */
export interface PanelRole {
  id: string;
  name: string;
  position: number;
  color: number;
  managed: boolean;
}

/** Resume um painel de cargos por reação para exibição. */
export function formatReactionRolePanelSummary(panel: ReactionRolePanel): string {
  const state = panel.message_id ? "publicado" : "não publicado";
  return `${panel.title}: ${panel.pairs.length} par(es), modo ${panel.mode}, ${state}`;
}

/** Evento de auditoria do painel (quem fez o quê, quando). Só o time lê. */
export interface AuditEvent {
  id: string;
  occurred_at: string;
  actor_id: string;
  actor_name: string;
  action: string;
  guild_id: string | null;
  details: Record<string, unknown>;
}

export interface AdminGuildOverview {
  id: string;
  name: string;
  sophia_present: boolean;
  config: GuildConfig | null;
  reaction_role_panels: number;
  button_role_bindings: number;
}

/** Dashboard privado do time (GET /api/admin/overview). */
export interface AdminOverview {
  services: {
    panel: { up: boolean; uptime_seconds?: number;
             requests_total?: number; errors_5xx_total?: number };
    bot: { reachable: boolean; guilds_total: number; presence: string;
           error?: string };
    storage: { storage_backend: string; mongodb_configured: boolean;
               database_configured: boolean };
  };
  totals: Record<string, number>;
  guilds: AdminGuildOverview[];
  recent_events: AuditEvent[];
}

export interface AdminEventsResponse {
  events: AuditEvent[];
}

/** RBAC da administração: usuário -> perfil -> permissões -> funcionalidades.
 * Perfis/permissões/funcionalidades são cadastros (CRUD), então os códigos
 * são dinâmicos; os padrões semeados incluem admin/operator/auditor/viewer. */
export type AdminProfile = string;
export type AdminPermission = string;

export interface RbacFeature {
  id: string; name: string; description: string; active: boolean;
  category_id?: string | null; menu_id?: string | null;
  created_at: string; updated_at: string;
}
/** Modelo empresa/token: cliente via SSO Discord + token rolante (7 dias). */
export interface Company { id: string; name: string; guild_ids: string[];
  active: boolean; created_at: string; updated_at: string; }
export interface Category { id: string; name: string;
  company_id: string | null; description: string; sort_order: number;
  active: boolean; created_at: string; updated_at: string; }
export interface MenuItem { id: string; name: string; category_id: string;
  route: string; feature_id: string | null; sort_order: number;
  active: boolean; created_at: string; updated_at: string; }
export interface SubFeature { id: string; name: string; feature_id: string;
  description: string; active: boolean;
  created_at: string; updated_at: string; }
export interface ApplicationUser { id: string; discord_user_id: string;
  company_id: string; profile_ids: string[]; name: string; active: boolean;
  created_at: string; updated_at: string; }
/** Token sem hash/texto puro; o texto puro só volta na emissão. */
export interface AccessToken { id: string; user_id: string; company_id: string;
  profile_ids: string[]; issued_at: string; expires_at: string;
  last_used_at: string | null; revoked_at: string | null; active: boolean; }
export interface RbacPermission extends RbacFeature { feature_ids: string[]; }
export interface RbacProfile extends RbacFeature { permission_ids: string[]; }

export interface AdminMe {
  username: string;
  actor_id?: string;
  profile: AdminProfile;
  permissions: AdminPermission[];
  csrf_token: string;
}

export interface AdminUser {
  username: string;
  disabled: boolean;
  profile: AdminProfile;
  permissions: AdminPermission[];
  created_at: string;
  created_by: string;
}
