import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
os.environ["SOPHIA_STATE_FILE"] = str(Path(tempfile.mkdtemp()) / "state.json")

import panel_api  # noqa: E402


class PanelApiTest(unittest.TestCase):
    def setUp(self):
        panel_api.save_state({})

    def test_set_and_load_key(self):
        panel_api.set_key("welcome", "Bem-vindo(a), {membro}!")
        self.assertEqual(panel_api.load_state()["welcome"], "Bem-vindo(a), {membro}!")

    def test_rejects_unknown_key(self):
        with self.assertRaises(KeyError):
            panel_api.set_key("segredo", "x")

    def test_add_ticket(self):
        state = panel_api.add_ticket("Não consigo pegar o cargo Dev")
        self.assertEqual(state["tickets"][0]["status"], "Aberto")

    def test_ticket_requires_title(self):
        with self.assertRaises(ValueError):
            panel_api.add_ticket("  ")

    def test_discord_exchange_requires_env(self):
        os.environ.pop("DISCORD_CLIENT_ID", None)
        os.environ.pop("DISCORD_CLIENT_SECRET", None)
        with self.assertRaises(RuntimeError):
            panel_api.exchange_discord_code("code", "http://localhost:8080/")


if __name__ == "__main__":
    unittest.main()


class WriteAccessTest(unittest.TestCase):
    def test_loopback_allowed(self):
        self.assertTrue(panel_api.is_write_allowed("127.0.0.1", None))

    def test_remote_without_token_blocked(self):
        os.environ.pop("SOPHIA_PANEL_TOKEN", None)
        self.assertFalse(panel_api.is_write_allowed("203.0.113.10", None))

    def test_remote_with_token_allowed(self):
        os.environ["SOPHIA_PANEL_TOKEN"] = "segredo-de-teste"
        self.assertTrue(panel_api.is_write_allowed("203.0.113.10", "segredo-de-teste"))
        os.environ.pop("SOPHIA_PANEL_TOKEN", None)
