import sqlite3
import unittest

from business_secretary import (
    business_connections_for_owner,
    claim_business_message,
    connection_permissions,
    consume_business_quota,
    init_business_schema,
    load_history,
    save_connection,
    save_history,
    set_business_auto_reply,
)


class BusinessSecretaryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        init_business_schema(self.db)

    def add_connection(self, connection_id="conn-a", owner_id=100, enabled=True, can_reply=True):
        save_connection(self.db, {
            "id": connection_id,
            "user": {"id": owner_id},
            "is_enabled": enabled,
            "can_reply": can_reply,
            "rights": {},
        })

    def test_connection_is_disabled_for_auto_reply_by_default(self):
        self.add_connection()
        self.assertEqual(
            connection_permissions(self.db, "conn-a"),
            {
                "owner_id": 100,
                "is_enabled": 1,
                "can_reply": 1,
                "auto_reply_enabled": 0,
            },
        )

    def test_missing_or_revoked_connection_fails_closed(self):
        self.assertIsNone(connection_permissions(self.db, "missing"))
        self.add_connection(enabled=False, can_reply=True)
        state = connection_permissions(self.db, "conn-a")
        self.assertEqual((state["is_enabled"], state["can_reply"], state["auto_reply_enabled"]), (0, 1, 0))

    def test_explicit_opt_in_is_owner_scoped_and_permission_scoped(self):
        self.add_connection("ready", 100, True, True)
        self.add_connection("no-rights", 100, True, False)
        self.add_connection("other-owner", 200, True, True)
        self.assertEqual(set_business_auto_reply(self.db, 100, True), 1)
        self.assertEqual(connection_permissions(self.db, "ready")["auto_reply_enabled"], 1)
        self.assertEqual(connection_permissions(self.db, "no-rights")["auto_reply_enabled"], 0)
        self.assertEqual(connection_permissions(self.db, "other-owner")["auto_reply_enabled"], 0)
        self.assertEqual(set_business_auto_reply(self.db, 100, False), 2)
        self.assertEqual(connection_permissions(self.db, "ready")["auto_reply_enabled"], 0)

    def test_permission_revocation_immediately_disables_opt_in(self):
        self.add_connection()
        set_business_auto_reply(self.db, 100, True)
        save_connection(self.db, {
            "id": "conn-a", "user": {"id": 100}, "is_enabled": True,
            "can_reply": False, "rights": {},
        })
        state = connection_permissions(self.db, "conn-a")
        self.assertEqual((state["can_reply"], state["auto_reply_enabled"]), (0, 0))

    def test_history_isolated_by_connection_and_chat(self):
        self.add_connection("conn-a")
        self.add_connection("conn-b")
        save_history(self.db, "conn-a", 200, [{"role": "user", "content": "one"}])
        save_history(self.db, "conn-a", 201, [{"role": "user", "content": "two"}])
        save_history(self.db, "conn-b", 200, [{"role": "user", "content": "three"}])
        self.assertEqual(load_history(self.db, "conn-a", 200)[0]["content"], "one")
        self.assertEqual(load_history(self.db, "conn-a", 201)[0]["content"], "two")
        self.assertEqual(load_history(self.db, "conn-b", 200)[0]["content"], "three")

    def test_history_is_bounded_and_invalid_entries_are_discarded(self):
        self.add_connection("conn-a")
        items = [{"role": "user", "content": str(i)} for i in range(12)]
        items.extend([{"role": "system", "content": "bad"}, "bad"])
        save_history(self.db, "conn-a", 200, items, limit=6)
        loaded = load_history(self.db, "conn-a", 200, limit=6)
        self.assertEqual(len(loaded), 6)
        self.assertEqual(loaded[0]["content"], "6")

    def test_duplicate_business_update_is_claimed_only_once(self):
        self.add_connection()
        self.assertTrue(claim_business_message(self.db, "conn-a", 200, 17, now=1000))
        self.assertFalse(claim_business_message(self.db, "conn-a", 200, 17, now=1001))
        self.assertTrue(claim_business_message(self.db, "conn-a", 201, 17, now=1001))
        self.assertTrue(claim_business_message(self.db, "conn-a", 200, 18, now=1001))

    def test_daily_quota_is_atomic_and_per_connection(self):
        self.add_connection("conn-a")
        self.add_connection("conn-b")
        self.assertTrue(consume_business_quota(self.db, "conn-a", 2, "2026-12-23"))
        self.assertTrue(consume_business_quota(self.db, "conn-a", 2, "2026-12-23"))
        self.assertFalse(consume_business_quota(self.db, "conn-a", 2, "2026-12-23"))
        self.assertTrue(consume_business_quota(self.db, "conn-b", 2, "2026-12-23"))
        self.assertFalse(consume_business_quota(self.db, "conn-a", 0, "2026-12-24"))

    def test_owner_status_lists_only_their_connections(self):
        self.add_connection("one", 100)
        self.add_connection("two", 200)
        self.assertEqual([x["connection_id"] for x in business_connections_for_owner(self.db, 100)], ["one"])

    def test_legacy_schema_is_upgraded_with_safe_default(self):
        legacy = sqlite3.connect(":memory:")
        legacy.execute("""CREATE TABLE business_connections (
            connection_id TEXT PRIMARY KEY, owner_id INTEGER NOT NULL,
            is_enabled INTEGER NOT NULL DEFAULT 0, can_reply INTEGER NOT NULL DEFAULT 0,
            updated_at INTEGER NOT NULL
        )""")
        legacy.execute(
            "INSERT INTO business_connections VALUES (?, ?, ?, ?, ?)",
            ("old", 100, 1, 1, 1),
        )
        init_business_schema(legacy)
        row = legacy.execute(
            "SELECT auto_reply_enabled FROM business_connections WHERE connection_id='old'"
        ).fetchone()
        self.assertEqual(row[0], 0)
        legacy.close()


if __name__ == "__main__":
    unittest.main()
