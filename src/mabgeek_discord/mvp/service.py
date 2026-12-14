"""Serviço do MVP: servidores → canais → mensagens → anexos → arquivo."""
from __future__ import annotations
import json
from datetime import datetime, timezone
from ..client import Attachment, DiscordClient
from .domain import ArchiveEntry, Manifest, archive_path, sha256_hex, slugify
from .ports import StoragePort

TEXT_CHANNEL_TYPES = {0, 5}  # texto e anúncios

class ReadonlySyncService:
    def __init__(self, client: DiscordClient, storage: StoragePort) -> None:
        self._client = client
        self._storage = storage

    def sync(self, guild_id: str | None = None,
             channel_ids: list[str] | None = None, limit: int = 50) -> Manifest:
        previous = self._storage.read_manifest() or {}
        known = {str(e.get("attachment_id")) for e in previous.get("entries", [])}
        entries: list[ArchiveEntry] = [
            ArchiveEntry(**{k: e[k] for k in ArchiveEntry.__dataclass_fields__})
            for e in previous.get("entries", []) if e.get("attachment_id")
        ]
        guilds = self._client.list_guilds()
        if guild_id:
            guilds = [g for g in guilds if g.id == guild_id]
        for guild in guilds:
            channels = [c for c in self._client.list_channels(guild.id)
                        if c.type in TEXT_CHANNEL_TYPES]
            if channel_ids:
                channels = [c for c in channels if c.id in channel_ids]
            for channel in channels:
                messages = self._client.list_messages(channel.id, limit=limit)
                index = [{"id": m.id, "author": m.author, "content": m.content,
                          "timestamp": m.timestamp,
                          "attachments": [a.filename for a in m.attachments]}
                         for m in messages]
                self._storage.put(
                    f"{slugify(guild.name,'servidor')}/{slugify(channel.name,'canal')}/mensagens.json",
                    json.dumps(index, ensure_ascii=False, indent=2).encode("utf-8"))
                for message in messages:
                    for attachment in message.attachments:
                        if attachment.id in known:
                            continue
                        data = self._client.fetch_attachment_bytes(attachment)
                        path = archive_path(guild.name, channel.name,
                                            message.timestamp, attachment.filename,
                                            attachment.id)
                        self._storage.put(path, data)
                        entries.append(ArchiveEntry(
                            guild_id=guild.id, guild_name=guild.name,
                            channel_id=channel.id, channel_name=channel.name,
                            message_id=message.id, attachment_id=attachment.id,
                            filename=attachment.filename, path=path,
                            size=len(data), sha256=sha256_hex(data),
                            timestamp=message.timestamp, author=message.author))
                        known.add(attachment.id)
        manifest = Manifest(
            generated_at=datetime.now(timezone.utc).isoformat(), entries=entries)
        self._storage.put("manifest.json",
            json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2).encode("utf-8"))
        return manifest
