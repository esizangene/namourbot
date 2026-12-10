"""Persistence helpers for Telegram Business secretary conversations."""
import json
import time


def init_business_schema(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS business_connections (
        connection_id TEXT PRIMARY KEY,
        owner_id INTEGER NOT NULL,
        is_enabled INTEGER NOT NULL DEFAULT 0,
        can_reply INTEGER NOT NULL DEFAULT 0,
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
    """)
    conn.commit()


def save_connection(conn, connection):
    rights = connection.get("rights") or {}
    conn.execute(
        """INSERT INTO business_connections
           (connection_id, owner_id, is_enabled, can_reply, updated_at)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(connection_id) DO UPDATE SET
             owner_id=excluded.owner_id,
             is_enabled=excluded.is_enabled,
             can_reply=excluded.can_reply,
             updated_at=excluded.updated_at""",
        (
            connection["id"],
            connection["user"]["id"],
            int(bool(connection.get("is_enabled"))),
            int(bool(connection.get("can_reply", rights.get("can_reply")))),
            int(time.time()),
        ),
    )
    conn.commit()


def connection_permissions(conn, connection_id):
    row = conn.execute(
        "SELECT owner_id, is_enabled, can_reply FROM business_connections WHERE connection_id=?",
        (connection_id,),
    ).fetchone()
    if not row:
        return None
    if isinstance(row, dict):
        return row
    return {"owner_id": row[0], "is_enabled": row[1], "can_reply": row[2]}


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
    return value[-limit:] if isinstance(value, list) else []


def save_history(conn, connection_id, chat_id, history, limit=8):
    bounded = history[-limit:]
    conn.execute(
        """INSERT INTO business_history(connection_id, chat_id, history_json, updated_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(connection_id, chat_id) DO UPDATE SET
             history_json=excluded.history_json, updated_at=excluded.updated_at""",
        (connection_id, chat_id, json.dumps(bounded, ensure_ascii=False), int(time.time())),
    )
    conn.commit()
