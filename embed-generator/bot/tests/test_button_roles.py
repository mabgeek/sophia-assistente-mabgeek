"""Testes do módulo de button roles (unittest, sem dependências).

Uso (a partir da raiz do projeto):
    python3 -m unittest discover -s bot/tests -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from button_roles import (  # noqa: E402
    ButtonRoleInteractionHandler,
    InMemoryRoleBindingRepository,
    InvalidCustomIdError,
    JsonFileRoleBindingRepository,
    RoleBinding,
    RoleToggleService,
    ToggleAction,
    UnknownCustomIdError,
    create_repository_from_env,
    is_button_role_custom_id,
    make_custom_id,
    parse_custom_id,
)

ROLE_EVENTOS = 111111111111111111
ROLE_GAMES = 222222222222222222


def make_service() -> RoleToggleService:
    repository = InMemoryRoleBindingRepository(
        [
            RoleBinding("sophia:role:eventos", ROLE_EVENTOS, "Eventos"),
            RoleBinding("sophia:role:games", ROLE_GAMES, "Games"),
        ]
    )
    return RoleToggleService(repository)


class FakeMember:
    """Membro falso que implementa a MemberPort para os testes."""

    def __init__(self, role_ids=()):
        self._role_ids = set(role_ids)

    @property
    def role_ids(self):
        return frozenset(self._role_ids)

    def add_role(self, role_id):
        self._role_ids.add(role_id)

    def remove_role(self, role_id):
        self._role_ids.discard(role_id)


class CustomIdTest(unittest.TestCase):
    def test_make_and_parse_round_trip(self):
        self.assertEqual(make_custom_id("eventos"), "sophia:role:eventos")
        self.assertEqual(parse_custom_id("sophia:role:eventos"), "eventos")
        self.assertTrue(is_button_role_custom_id("sophia:role:games-2"))

    def test_invalid_custom_ids(self):
        for bad in ["", "eventos", "sophia:role:", "sophia:role:Eventos",
                    "sophia:role:com espaço", "outro:role:eventos",
                    "sophia:role:" + "x" * 100]:
            with self.subTest(custom_id=bad):
                self.assertFalse(is_button_role_custom_id(bad))
                with self.assertRaises(InvalidCustomIdError):
                    parse_custom_id(bad)
        with self.assertRaises(InvalidCustomIdError):
            make_custom_id("Slug Inválido")


class ToggleServiceTest(unittest.TestCase):
    def test_toggle_adds_then_removes(self):
        service = make_service()
        added = service.toggle("sophia:role:eventos", current_role_ids={999})
        self.assertEqual(added.action, ToggleAction.ADDED)
        self.assertEqual(added.role_id, ROLE_EVENTOS)
        self.assertEqual(added.updated_role_ids, frozenset({999, ROLE_EVENTOS}))
        self.assertIn("adicionado", added.message_pt_br)

        removed = service.toggle("sophia:role:eventos", added.updated_role_ids)
        self.assertEqual(removed.action, ToggleAction.REMOVED)
        self.assertEqual(removed.updated_role_ids, frozenset({999}))
        self.assertIn("removido", removed.message_pt_br)

    def test_toggle_is_independent_per_button(self):
        service = make_service()
        result = service.toggle("sophia:role:games", current_role_ids={ROLE_EVENTOS})
        self.assertEqual(result.updated_role_ids, frozenset({ROLE_EVENTOS, ROLE_GAMES}))

    def test_unknown_custom_id_raises(self):
        service = make_service()
        with self.assertRaises(UnknownCustomIdError):
            service.toggle("sophia:role:inexistente", current_role_ids=set())

    def test_invalid_custom_id_raises(self):
        service = make_service()
        with self.assertRaises(InvalidCustomIdError):
            service.toggle("botao-qualquer", current_role_ids=set())


class HandlerTest(unittest.TestCase):
    def test_handler_applies_toggle_on_member(self):
        handler = ButtonRoleInteractionHandler(make_service())
        member = FakeMember()
        result = handler.handle("sophia:role:eventos", member)
        self.assertEqual(result.action, ToggleAction.ADDED)
        self.assertEqual(member.role_ids, frozenset({ROLE_EVENTOS}))
        result = handler.handle("sophia:role:eventos", member)
        self.assertEqual(result.action, ToggleAction.REMOVED)
        self.assertEqual(member.role_ids, frozenset())

    def test_handler_ignores_other_components(self):
        handler = ButtonRoleInteractionHandler(make_service())
        member = FakeMember({ROLE_GAMES})
        self.assertIsNone(handler.handle("sophia:interesses", member))
        self.assertIsNone(handler.handle(None, member))
        self.assertEqual(member.role_ids, frozenset({ROLE_GAMES}))

    def test_handler_unknown_binding_raises(self):
        handler = ButtonRoleInteractionHandler(make_service())
        with self.assertRaises(UnknownCustomIdError):
            handler.handle("sophia:role:sumiu", FakeMember())


class PersistenceTest(unittest.TestCase):
    def test_json_repository_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "button_roles.json"
            repository = JsonFileRoleBindingRepository(path)
            repository.save(RoleBinding("sophia:role:eventos", ROLE_EVENTOS, "Eventos"))
            repository.save(RoleBinding("sophia:role:games", ROLE_GAMES, "Games"))

            reloaded = JsonFileRoleBindingRepository(path)
            self.assertEqual(
                [b.custom_id for b in reloaded.list_all()],
                ["sophia:role:eventos", "sophia:role:games"],
            )
            self.assertEqual(reloaded.get("sophia:role:eventos").role_id, ROLE_EVENTOS)

            self.assertTrue(reloaded.delete("sophia:role:games"))
            self.assertFalse(reloaded.delete("sophia:role:games"))
            again = JsonFileRoleBindingRepository(path)
            self.assertEqual(len(again.list_all()), 1)
            # arquivo continua JSON válido
            json.loads(path.read_text(encoding="utf-8"))

    def test_binding_validation(self):
        with self.assertRaises(InvalidCustomIdError):
            RoleBinding("sem-padrao", ROLE_EVENTOS)
        with self.assertRaises(ValueError):
            RoleBinding("sophia:role:eventos", 0)

    def test_create_repository_from_env_seeds_bindings(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "roles.json")
            environ = {
                "SOPHIA_BUTTON_ROLES_FILE": path,
                "SOPHIA_BUTTON_ROLE_BINDINGS": json.dumps(
                    [{"custom_id": "sophia:role:eventos",
                      "role_id": ROLE_EVENTOS, "label": "Eventos"}]
                ),
            }
            repository = create_repository_from_env(environ)
            self.assertEqual(repository.get("sophia:role:eventos").role_id, ROLE_EVENTOS)
            # segunda criação sem seed mantém o que foi persistido
            repository2 = create_repository_from_env(
                {"SOPHIA_BUTTON_ROLES_FILE": path}
            )
            self.assertEqual(len(repository2.list_all()), 1)


if __name__ == "__main__":
    unittest.main()
