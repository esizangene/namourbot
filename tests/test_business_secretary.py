import sqlite3
import unittest

from business_secretary import (
    connection_permissions,
    init_business_schema,
    load_history,
    save_connection,
    save_history,
)


class BusinessSecretaryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        init_business_schema(self.db)

    def test_connection_permission_is_saved(self):
        save_connection(self.db, {
            "id": "conn-a", "user": {"id": 100}, "is_enabled": True,
            "can_reply": True, "rights": {},
        })
        self.assertEqual(
            connection_permissions(self.db, "conn-a"),
            {"owner_id": 100, "is_enabled": 1, "can_reply": 1},
        )

    def test_disabled_or_missing_connection_fails_closed(self):
        self.assertIsNone(connection_permissions(self.db, "missing"))
        save_connection(self.db, {
            "id": "conn-a", "user": {"id": 100}, "is_enabled": False,
            "rights": {"can_reply": True},
        })
        state = connection_permissions(self.db, "conn-a")
        self.assertFalse(state["is_enabled"])
        self.assertTrue(state["can_reply"])

    def test_revocation_updates_permission(self):
        save_connection(self.db, {
            "id": "conn-a", "user": {"id": 100}, "is_enabled": True,
            "rights": {"can_reply": True},
        })
        save_connection(self.db, {
            "id": "conn-a", "user": {"id": 100}, "is_enabled": False,
            "rights": {"can_reply": False},
        })
        state = connection_permissions(self.db, "conn-a")
        self.assertEqual((state["is_enabled"], state["can_reply"]), (0, 0))


    def test_top_level_can_reply_is_honored(self):
        save_connection(self.db, {
            "id": "conn-top", "user": {"id": 101}, "is_enabled": True,
            "can_reply": False, "rights": {"can_reply": True},
        })
        state = connection_permissions(self.db, "conn-top")
        self.assertFalse(state["can_reply"])

    def test_history_isolated_by_connection_and_chat(self):
        save_history(self.db, "conn-a", 200, [{"role": "user", "content": "one"}])
        save_history(self.db, "conn-a", 201, [{"role": "user", "content": "two"}])
        save_history(self.db, "conn-b", 200, [{"role": "user", "content": "three"}])
        self.assertEqual(load_history(self.db, "conn-a", 200)[0]["content"], "one")
        self.assertEqual(load_history(self.db, "conn-a", 201)[0]["content"], "two")
        self.assertEqual(load_history(self.db, "conn-b", 200)[0]["content"], "three")

    def test_history_is_bounded(self):
        items = [{"role": "user", "content": str(i)} for i in range(12)]
        save_history(self.db, "conn-a", 200, items, limit=6)
        self.assertEqual(len(load_history(self.db, "conn-a", 200, limit=6)), 6)
        self.assertEqual(load_history(self.db, "conn-a", 200, limit=6)[0]["content"], "6")


if __name__ == "__main__":
    unittest.main()
