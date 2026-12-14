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
