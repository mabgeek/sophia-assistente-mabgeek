"""Adaptadores de armazenamento: pasta local e Dropbox (token por ambiente)."""
from __future__ import annotations
import json, os
from pathlib import Path
from ..client import HttpRequest, Transport, _urllib_transport

DROPBOX_TOKEN_ENV = "DROPBOX_ACCESS_TOKEN"
DROPBOX_UPLOAD_URL = "https://content.dropboxapi.com/2/files/upload"
DROPBOX_DOWNLOAD_URL = "https://content.dropboxapi.com/2/files/download"

class MissingDropboxTokenError(RuntimeError):
    pass

class LocalStorage:
    """Grava numa pasta local — pode ser a pasta sincronizada do Dropbox."""
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
    def put(self, relative_path: str, data: bytes) -> str:
        target = self.root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return str(target)
    def read_manifest(self) -> dict | None:
        path = self.root / "manifest.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return None

class DropboxStorage:
    """Upload direto na API do Dropbox; token só de DROPBOX_ACCESS_TOKEN."""
    def __init__(self, token: str | None = None, root: str = "/Sophia",
                 transport: Transport | None = None) -> None:
        resolved = token if token is not None else os.environ.get(DROPBOX_TOKEN_ENV, "")
        if not resolved:
            raise MissingDropboxTokenError(
                f"Variável de ambiente {DROPBOX_TOKEN_ENV} não definida.")
        self._token = resolved
        self._root = "/" + root.strip("/")
        self._transport = transport or _urllib_transport
    def _headers(self, api_arg: dict) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}",
                "Dropbox-API-Arg": json.dumps(api_arg),
                "Content-Type": "application/octet-stream"}
    def put(self, relative_path: str, data: bytes) -> str:
        path = f"{self._root}/{relative_path.lstrip('/')}"
        request = HttpRequest(method="POST", url=DROPBOX_UPLOAD_URL,
            headers=self._headers({"path": path, "mode": "overwrite", "autorename": False}),
            body=data)
        self._transport(request)
        return path
    def read_manifest(self) -> dict | None:
        path = f"{self._root}/manifest.json"
        request = HttpRequest(method="POST", url=DROPBOX_DOWNLOAD_URL,
            headers=self._headers({"path": path}), body=b"")
        try:
            return json.loads(self._transport(request).decode("utf-8"))
        except Exception:
            return None
