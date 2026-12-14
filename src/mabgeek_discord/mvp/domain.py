"""Domínio do MVP somente leitura: caminhos de arquivo e manifest."""
from __future__ import annotations
import hashlib, re, unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

def slugify(value: str, fallback: str = "sem-nome") -> str:
    text = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text or fallback

def safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", Path(name).name)
    return cleaned or "arquivo"

@dataclass(frozen=True)
class ArchiveEntry:
    guild_id: str; guild_name: str; channel_id: str; channel_name: str
    message_id: str; attachment_id: str; filename: str; path: str
    size: int; sha256: str; timestamp: str; author: str
    def to_dict(self): return asdict(self)

@dataclass
class Manifest:
    generated_at: str
    entries: list[ArchiveEntry] = field(default_factory=list)
    def known_attachment_ids(self) -> set[str]:
        return {e.attachment_id for e in self.entries}
    def to_dict(self):
        return {"generated_at": self.generated_at, "total": len(self.entries),
                "entries": [e.to_dict() for e in self.entries]}

def archive_path(guild_name: str, channel_name: str, timestamp: str, filename: str, attachment_id: str) -> str:
    """servidor/canal/AAAA-MM-DD/<id>-<arquivo> — pronto p/ Dropbox."""
    date = (timestamp or "")[:10] if len(timestamp or "") >= 10 else "sem-data"
    return f"{slugify(guild_name,'servidor')}/{slugify(channel_name,'canal')}/{date}/{attachment_id}-{safe_filename(filename)}"

def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
