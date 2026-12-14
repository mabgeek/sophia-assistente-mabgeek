import json

from mabgeek_discord import cli
from mabgeek_discord.client import Guild


class FakeClient:
    def list_guilds(self):
        return [Guild(id="111", name="Mab Geek")]


def test_cli_guilds_json(capsys):
    assert cli.main(["guilds"], client=FakeClient()) == 0
    assert json.loads(capsys.readouterr().out) == [{"id": "111", "name": "Mab Geek"}]


def test_cli_missing_token_error(monkeypatch, capsys):
    monkeypatch.delenv("DISCORD_BOT_TOKEN", raising=False)
    assert cli.main(["guilds"]) == 1
    assert "DISCORD_BOT_TOKEN" in capsys.readouterr().err
