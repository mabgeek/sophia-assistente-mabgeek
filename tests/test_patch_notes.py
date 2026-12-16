"""Testes das patch notes: leitura da entrada, embed única e publicação."""

from __future__ import annotations

import json

import pytest

from mabgeek_discord.client import DiscordClient, HttpRequest
from mabgeek_discord.patch_notes import (
    PatchNotesError,
    build_embed,
    dry_run,
    latest_entry,
    publish_latest,
)

SAMPLE = """# Patch notes

## Não lançado (`develop`)

### 2026-12-16 — Sessão persistente (PR nº 33)

- Sessão guardada no servidor.
- Impacto: menos login repetido.

### 2026-12-16 — Back-end do front (PR nº 32)

- Dados reais por servidor.

## v0.8.0 — 2026-12-14
"""


def test_latest_entry_is_first_of_unreleased_block() -> None:
    entry = latest_entry(SAMPLE)
    assert entry.title == "2026-12-16 — Sessão persistente (PR nº 33)"
    assert "menos login repetido" in entry.body
    assert "Back-end" not in entry.body


def test_latest_entry_requires_unreleased_block() -> None:
    with pytest.raises(PatchNotesError):
        latest_entry("# Patch notes\n\n## v0.8.0\n")


def test_build_embed_single_and_within_limits() -> None:
    embed = build_embed(latest_entry(SAMPLE))
    assert embed["title"].startswith("📝 Atualização da Sophia — 2026-12-16")
    assert len(embed["title"]) <= 256
    assert len(embed["description"]) <= 4096
    assert embed["color"] == 0x8B5CF6


def test_publish_posts_single_embed_as_bot(tmp_path, monkeypatch) -> None:
    path = tmp_path / "patch-notes.md"
    path.write_text(SAMPLE, encoding="utf-8")
    monkeypatch.setenv("SOPHIA_UPDATES_CHANNEL_ID", "123456")
    seen: list[HttpRequest] = []

    def transport(request: HttpRequest) -> bytes:
        seen.append(request)
        return json.dumps(
            {"id": "999", "channel_id": "123456", "author": {"username": "Sophia"},
             "content": "", "timestamp": "2026-12-16T00:00:00Z", "attachments": []}
        ).encode()

    client = DiscordClient(token="token-de-teste", transport=transport)
    result = publish_latest(path, client=client)
    assert result == {
        "published": True,
        "channel_id": "123456",
        "message_id": "999",
        "title": "2026-12-16 — Sessão persistente (PR nº 33)",
    }
    assert len(seen) == 1
    assert seen[0].url.endswith("/channels/123456/messages")
    payload = json.loads(seen[0].body or b"{}")
    assert len(payload["embeds"]) == 1  # embed única
    assert "token-de-teste" not in json.dumps(payload)


def test_publish_without_channel_config_fails_clearly(tmp_path, monkeypatch) -> None:
    path = tmp_path / "patch-notes.md"
    path.write_text(SAMPLE, encoding="utf-8")
    monkeypatch.delenv("SOPHIA_UPDATES_CHANNEL_ID", raising=False)
    with pytest.raises(PatchNotesError, match="SOPHIA_UPDATES_CHANNEL_ID"):
        publish_latest(path, client=DiscordClient(token="x", transport=lambda r: b"{}"))


def test_dry_run_needs_no_secret(tmp_path) -> None:
    path = tmp_path / "patch-notes.md"
    path.write_text(SAMPLE, encoding="utf-8")
    result = dry_run(path)
    assert result["published"] is False
    assert len(result["embeds"]) == 1
