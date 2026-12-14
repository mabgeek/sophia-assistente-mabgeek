import json

import pytest

from mabgeek_discord import DiscordClient, MissingTokenError
from mabgeek_discord.client import Attachment, HttpRequest, Message


class FakeTransport:
    """Transporte falso: registra requisições e responde por URL, sem rede."""

    def __init__(self, routes):
        self.routes = routes
        self.requests: list[HttpRequest] = []

    def __call__(self, request: HttpRequest) -> bytes:
        self.requests.append(request)
        for prefix, payload in self.routes.items():
            if request.url.startswith(prefix):
                if isinstance(payload, bytes):
                    return payload
                return json.dumps(payload).encode()
        raise AssertionError(f"URL inesperada: {request.url}")


def make_client(routes):
    transport = FakeTransport(routes)
    return DiscordClient(token="token-de-teste", transport=transport), transport


def test_missing_token_raises(monkeypatch):
    monkeypatch.delenv("DISCORD_BOT_TOKEN", raising=False)
    with pytest.raises(MissingTokenError):
        DiscordClient()


def test_token_from_env(monkeypatch):
    monkeypatch.setenv("DISCORD_BOT_TOKEN", "token-do-ambiente")
    transport = FakeTransport({"https://discord.com/api/v10/users/@me/guilds": []})
    DiscordClient(transport=transport).list_guilds()
    assert transport.requests[0].headers["Authorization"] == "Bot token-do-ambiente"


def test_list_guilds_request_and_parsing():
    client, transport = make_client(
        {"https://discord.com/api/v10/users/@me/guilds": [{"id": "111", "name": "Mab Geek"}]}
    )
    guilds = client.list_guilds()
    assert [(g.id, g.name) for g in guilds] == [("111", "Mab Geek")]
    req = transport.requests[0]
    assert req.method == "GET"
    assert req.headers["Authorization"] == "Bot token-de-teste"


def test_list_channels():
    client, transport = make_client(
        {
            "https://discord.com/api/v10/guilds/111/channels": [
                {"id": "222", "name": "roteiros", "type": 0, "guild_id": "111"}
            ]
        }
    )
    channels = client.list_channels("111")
    assert channels[0].name == "roteiros" and channels[0].guild_id == "111"
    assert transport.requests[0].url.endswith("/guilds/111/channels")


def test_list_messages_parsing_attachments_and_limit_clamp():
    payload = [
        {
            "id": "333",
            "channel_id": "222",
            "author": {"username": "ursula"},
            "content": "roteiro edição 2",
            "timestamp": "2026-12-13T15:00:00Z",
            "attachments": [
                {
                    "id": "444",
                    "filename": "roteiro.txt",
                    "url": "https://cdn.discordapp.com/roteiro.txt",
                    "size": 10,
                    "content_type": "text/plain",
                }
            ],
        }
    ]
    client, transport = make_client(
        {"https://discord.com/api/v10/channels/222/messages": payload}
    )
    messages = client.list_messages("222", limit=500)
    assert "limit=100" in transport.requests[0].url  # teto da API
    msg = messages[0]
    assert msg.author == "ursula" and msg.attachments[0].filename == "roteiro.txt"


def test_download_attachment_writes_file_without_token(tmp_path):
    client, transport = make_client({"https://cdn.discordapp.com/": b"conteudo"})
    attachment = Attachment(id="444", filename="../roteiro final.txt",
                            url="https://cdn.discordapp.com/roteiro.txt")
    path = client.download_attachment(attachment, tmp_path)
    assert path.read_bytes() == b"conteudo"
    assert path.parent == tmp_path  # sem escapar da pasta destino
    assert "Authorization" not in transport.requests[0].headers


def test_message_from_dict_defaults():
    msg = Message.from_dict({"id": "1"})
    assert msg.author == "" and msg.attachments == ()
