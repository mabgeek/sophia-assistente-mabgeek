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
