"""Ports (Ports & Adapters): armazenamento de arquivos do MVP."""
from __future__ import annotations
from typing import Protocol

class StoragePort(Protocol):
    """Destino dos arquivos organizados (local, Dropbox, ...)."""
    def put(self, relative_path: str, data: bytes) -> str:
        """Grava e devolve o caminho/identificador final."""
        ...
    def read_manifest(self) -> dict | None:
        """Manifest anterior, se existir (para deduplicação)."""
        ...
