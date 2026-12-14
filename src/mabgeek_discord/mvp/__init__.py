"""MVP somente leitura da Sophia: Discord → arquivo organizado (Dropbox)."""
from .domain import ArchiveEntry, Manifest, archive_path, slugify
from .ports import StoragePort
from .service import ReadonlySyncService
from .storage import DropboxStorage, LocalStorage, MissingDropboxTokenError

__all__ = ["ArchiveEntry", "Manifest", "archive_path", "slugify", "StoragePort",
           "ReadonlySyncService", "DropboxStorage", "LocalStorage",
           "MissingDropboxTokenError"]
