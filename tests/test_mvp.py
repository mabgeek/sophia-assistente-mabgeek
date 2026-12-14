"""Testes do MVP somente leitura, sem rede real (transporte falso)."""
import hashlib, json
from mabgeek_discord.client import DiscordClient, HttpRequest
from mabgeek_discord.mvp import DropboxStorage, LocalStorage, ReadonlySyncService, archive_path, slugify

def fake_transport(request: HttpRequest) -> bytes:
    url = request.url
    if url.endswith("/users/@me/guilds"):
        return json.dumps([{"id": "1", "name": "Mab Geek"}]).encode()
    if url.endswith("/guilds/1/channels"):
        return json.dumps([
            {"id": "10", "name": "roteiros", "type": 0, "guild_id": "1"},
            {"id": "11", "name": "voz", "type": 2, "guild_id": "1"}]).encode()
    if "/channels/10/messages" in url:
        return json.dumps([{
            "id": "100", "channel_id": "10", "content": "roteiro novo",
            "timestamp": "2026-12-14T10:00:00+00:00",
            "author": {"username": "equipe"},
            "attachments": [{"id": "1000", "filename": "roteiro.pdf",
                             "url": "https://cdn.example/roteiro.pdf", "size": 5}]}]).encode()
    if url == "https://cdn.example/roteiro.pdf":
        assert "Authorization" not in request.headers  # token não vai à CDN
        return b"PDF42"
    raise AssertionError(url)

def test_slug_and_path():
    assert slugify("Mab Geek!") == "mab-geek"
    assert archive_path("Mab Geek", "Roteiros", "2026-12-14T10:00:00", "a b.pdf", "9") == \
        "mab-geek/roteiros/2026-12-14/9-a_b.pdf"

def test_sync_end_to_end_local(tmp_path):
    client = DiscordClient(token="fake", transport=fake_transport)
    manifest = ReadonlySyncService(client, LocalStorage(tmp_path)).sync()
    assert manifest.to_dict()["total"] == 1
    entry = manifest.entries[0]
    assert entry.path == "mab-geek/roteiros/2026-12-14/1000-roteiro.pdf"
    assert entry.sha256 == hashlib.sha256(b"PDF42").hexdigest()
    assert (tmp_path / entry.path).read_bytes() == b"PDF42"
    assert (tmp_path / "manifest.json").exists()
    assert (tmp_path / "mab-geek/roteiros/mensagens.json").exists()
    # segunda execução deduplica pelo manifest
    again = ReadonlySyncService(client, LocalStorage(tmp_path)).sync()
    assert again.to_dict()["total"] == 1

def test_dropbox_adapter_uploads_with_env_token(monkeypatch):
    calls = []
    def transport(request):
        calls.append(request)
        return b"{}"
    monkeypatch.setenv("DROPBOX_ACCESS_TOKEN", "fake-dropbox")
    storage = DropboxStorage(root="/Sophia", transport=transport)
    path = storage.put("mab-geek/roteiros/2026-12-14/1-a.pdf", b"data")
    assert path == "/Sophia/mab-geek/roteiros/2026-12-14/1-a.pdf"
    assert calls[0].headers["Authorization"] == "Bearer fake-dropbox"
    assert json.loads(calls[0].headers["Dropbox-API-Arg"])["path"] == path
