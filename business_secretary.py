"""Persistence and safety controls for the Telegram Business secretary."""
import json
import time


def init_business_schema(conn):
    # SQLite foreign keys are connection-local and disabled by default.
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS business_connections (
        connection_id TEXT PRIMARY KEY,
        owner_id INTEGER NOT NULL,
        is_enabled INTEGER NOT NULL DEFAULT 0,
        can_reply INTEGER NOT NULL DEFAULT 0,
        auto_reply_enabled INTEGER NOT NULL DEFAULT 0,
        updated_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS business_history (
        connection_id TEXT NOT NULL,
        chat_id INTEGER NOT NULL,
        history_json TEXT NOT NULL,
        updated_at INTEGER NOT NULL,
        PRIMARY KEY (connection_id, chat_id),
        FOREIGN KEY (connection_id) REFERENCES business_connections(connection_id)
            ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS business_message_dedup (
        connection_id TEXT NOT NULL,
        chat_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        created_at INTEGER NOT NULL,
        PRIMARY KEY (connection_id, chat_id, message_id)
    );
    CREATE TABLE IF NOT EXISTS business_daily_usage (
        connection_id TEXT NOT NULL,
        usage_day TEXT NOT NULL,
        used INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (connection_id, usage_day),
        FOREIGN KEY (connection_id) REFERENCES business_connections(connection_id)
            ON DELETE CASCADE
    );
    """)
    # Upgrade databases created by the earlier Business-secretary preview.
    columns = {row[1] for row in conn.execute("PRAGMA table_info(business_connections)")}
    if "auto_reply_enabled" not in columns:
        conn.execute(
            "ALTER TABLE business_connections ADD COLUMN auto_reply_enabled INTEGER NOT NULL DEFAULT 0"
        )
    conn.commit()


def save_connection(conn, connection):
    rights = connection.get("rights") or {}
    is_enabled = int(bool(connection.get("is_enabled")))
    can_reply = int(bool(connection.get("can_reply", rights.get("can_reply"))))
    conn.execute(
        """INSERT INTO business_connections
           (connection_id, owner_id, is_enabled, can_reply, auto_reply_enabled, updated_at)
           VALUES (?, ?, ?, ?, 0, ?)
           ON CONFLICT(connection_id) DO UPDATE SET
             owner_id=excluded.owner_id,
             is_enabled=excluded.is_enabled,
             can_reply=excluded.can_reply,
             auto_reply_enabled=CASE
               WHEN excluded.is_enabled=0 OR excluded.can_reply=0 THEN 0
               ELSE business_connections.auto_reply_enabled
             END,
             updated_at=excluded.updated_at""",
        (
            connection["id"],
            connection["user"]["id"],
            is_enabled,
            can_reply,
            int(time.time()),
        ),
    )
    conn.commit()


def connection_permissions(conn, connection_id):
    row = conn.execute(
        """SELECT owner_id, is_enabled, can_reply, auto_reply_enabled
           FROM business_connections WHERE connection_id=?""",
        (connection_id,),
    ).fetchone()
    if not row:
        return None
    if isinstance(row, dict):
        return row
    return {
        "owner_id": row[0],
        "is_enabled": row[1],
        "can_reply": row[2],
        "auto_reply_enabled": row[3],
    }


def business_connections_for_owner(conn, owner_id):
    rows = conn.execute(
        """SELECT connection_id, is_enabled, can_reply, auto_reply_enabled
           FROM business_connections WHERE owner_id=? ORDER BY updated_at DESC""",
        (owner_id,),
    ).fetchall()
    return [dict(row) if hasattr(row, "keys") else {
        "connection_id": row[0], "is_enabled": row[1],
        "can_reply": row[2], "auto_reply_enabled": row[3],
    } for row in rows]


def set_business_auto_reply(conn, owner_id, enabled):
    if enabled:
        cur = conn.execute(
            """UPDATE business_connections SET auto_reply_enabled=1, updated_at=?
               WHERE owner_id=? AND is_enabled=1 AND can_reply=1""",
            (int(time.time()), owner_id),
        )
    else:
        cur = conn.execute(
            """UPDATE business_connections SET auto_reply_enabled=0, updated_at=?
               WHERE owner_id=?""",
            (int(time.time()), owner_id),
        )
    conn.commit()
    return cur.rowcount


def claim_business_message(conn, connection_id, chat_id, message_id, now=None):
    now = int(time.time()) if now is None else int(now)
    conn.execute("DELETE FROM business_message_dedup WHERE created_at < ?", (now - 3 * 86400,))
    cur = conn.execute(
        """INSERT OR IGNORE INTO business_message_dedup
           (connection_id, chat_id, message_id, created_at) VALUES (?, ?, ?, ?)""",
        (connection_id, chat_id, message_id, now),
    )
    conn.commit()
    return cur.rowcount == 1


def consume_business_quota(conn, connection_id, daily_limit, usage_day=None):
    if daily_limit <= 0:
        return False
    usage_day = usage_day or time.strftime("%Y-%m-%d", time.gmtime())
    cur = conn.execute(
        """INSERT INTO business_daily_usage(connection_id, usage_day, used)
           VALUES (?, ?, 1)
           ON CONFLICT(connection_id, usage_day) DO UPDATE SET used=used+1
           WHERE business_daily_usage.used < ?""",
        (connection_id, usage_day, daily_limit),
    )
    conn.commit()
    return cur.rowcount == 1


def load_history(conn, connection_id, chat_id, limit=8):
    row = conn.execute(
        "SELECT history_json FROM business_history WHERE connection_id=? AND chat_id=?",
        (connection_id, chat_id),
    ).fetchone()
    if not row:
        return []
    raw = row["history_json"] if hasattr(row, "keys") else row[0]
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return []
    if not isinstance(value, list):
        return []
    safe = [
        item for item in value
        if isinstance(item, dict)
        and item.get("role") in {"user", "assistant"}
        and isinstance(item.get("content"), str)
    ]
    return safe[-max(0, limit):] if limit > 0 else []


def save_history(conn, connection_id, chat_id, history, limit=8):
    bounded = [
        item for item in history
        if isinstance(item, dict)
        and item.get("role") in {"user", "assistant"}
        and isinstance(item.get("content"), str)
    ][-max(0, limit):] if limit > 0 else []
    conn.execute(
        """INSERT INTO business_history(connection_id, chat_id, history_json, updated_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(connection_id, chat_id) DO UPDATE SET
             history_json=excluded.history_json, updated_at=excluded.updated_at""",
        (connection_id, chat_id, json.dumps(bounded, ensure_ascii=False), int(time.time())),
    )
    conn.commit()
