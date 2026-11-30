"""Deterministic offline sync queue fixture used by the article's test cases."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class PayloadTooLargeError(ValueError):
    """Raised when a queued mutation exceeds the configured payload budget."""


class SyncEngine:
    """SQLite-backed offline mutation queue with idempotent server replay."""

    def __init__(self, db_path: str | Path, max_payload_bytes: int = 2048) -> None:
        self.db_path = str(db_path)
        self.max_payload_bytes = max_payload_bytes
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS queue (
                    queue_order INTEGER PRIMARY KEY AUTOINCREMENT,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    base_version INTEGER NOT NULL,
                    client_time INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT
                );
                CREATE TABLE IF NOT EXISTS entities (
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    PRIMARY KEY (entity_type, entity_id)
                );
                CREATE TABLE IF NOT EXISTS applied_operations (
                    idempotency_key TEXT PRIMARY KEY,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    applied_order INTEGER NOT NULL,
                    server_version INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS conflicts (
                    conflict_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idempotency_key TEXT NOT NULL,
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    client_payload TEXT NOT NULL,
                    server_payload TEXT NOT NULL,
                    client_base_version INTEGER NOT NULL,
                    server_version INTEGER NOT NULL,
                    reason TEXT NOT NULL
                );
                """
            )

    def enqueue(
        self,
        *,
        idempotency_key: str,
        entity_type: str,
        entity_id: str,
        action: str,
        payload: dict[str, Any],
        base_version: int = 0,
        client_time: int = 0,
    ) -> bool:
        """Persist a mutation once; returns False when the key was already queued."""
        encoded = json.dumps(payload, sort_keys=True)
        if len(encoded.encode("utf-8")) > self.max_payload_bytes:
            raise PayloadTooLargeError("payload exceeds the sync queue budget")
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT idempotency_key FROM queue WHERE idempotency_key = ?",
                (idempotency_key,),
            ).fetchone()
            if existing:
                return False
            conn.execute(
                """
                INSERT INTO queue (
                    idempotency_key, entity_type, entity_id, action, payload,
                    base_version, client_time
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    idempotency_key,
                    entity_type,
                    entity_id,
                    action,
                    encoded,
                    base_version,
                    client_time,
                ),
            )
        return True

    def sync_once(
        self,
        *,
        online: bool = True,
        token_valid: bool = True,
        fail_keys: set[str] | None = None,
    ) -> dict[str, int | str]:
        """Replay the durable queue once, preserving FIFO order."""
        if not online:
            return {"synced": 0, "deduplicated": 0, "conflicts": 0, "error": "offline"}
        if not token_valid:
            return {"synced": 0, "deduplicated": 0, "conflicts": 0, "error": "token_expired"}

        fail_keys = fail_keys or set()
        result = {"synced": 0, "deduplicated": 0, "conflicts": 0, "error": ""}
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM queue WHERE status = 'pending' ORDER BY queue_order"
            ).fetchall()
            for row in rows:
                key = row["idempotency_key"]
                conn.execute(
                    "UPDATE queue SET attempts = attempts + 1 WHERE idempotency_key = ?",
                    (key,),
                )
                if key in fail_keys:
                    conn.execute(
                        "UPDATE queue SET last_error = ? WHERE idempotency_key = ?",
                        ("transient network failure", key),
                    )
                    result["error"] = "transient_failure"
                    break

                already_applied = conn.execute(
                    "SELECT idempotency_key FROM applied_operations WHERE idempotency_key = ?",
                    (key,),
                ).fetchone()
                if already_applied:
                    conn.execute(
                        "UPDATE queue SET status = 'synced', last_error = NULL WHERE idempotency_key = ?",
                        (key,),
                    )
                    result["deduplicated"] = int(result["deduplicated"]) + 1
                    continue

                entity = conn.execute(
                    "SELECT * FROM entities WHERE entity_type = ? AND entity_id = ?",
                    (row["entity_type"], row["entity_id"]),
                ).fetchone()
                server_version = int(entity["version"]) if entity else 0
                if entity and server_version != int(row["base_version"]):
                    conn.execute(
                        """
                        INSERT INTO conflicts (
                            idempotency_key, entity_type, entity_id, client_payload,
                            server_payload, client_base_version, server_version, reason
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            key,
                            row["entity_type"],
                            row["entity_id"],
                            row["payload"],
                            entity["payload"],
                            row["base_version"],
                            server_version,
                            "server version advanced while the client was offline",
                        ),
                    )
                    conn.execute(
                        "UPDATE queue SET status = 'conflict' WHERE idempotency_key = ?",
                        (key,),
                    )
                    result["conflicts"] = int(result["conflicts"]) + 1
                    continue

                new_version = server_version + 1
                conn.execute(
                    """
                    INSERT INTO entities (entity_type, entity_id, payload, version)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(entity_type, entity_id)
                    DO UPDATE SET payload = excluded.payload, version = excluded.version
                    """,
                    (row["entity_type"], row["entity_id"], row["payload"], new_version),
                )
                conn.execute(
                    """
                    INSERT INTO applied_operations (
                        idempotency_key, entity_type, entity_id, applied_order, server_version
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        key,
                        row["entity_type"],
                        row["entity_id"],
                        int(row["queue_order"]),
                        new_version,
                    ),
                )
                conn.execute(
                    "UPDATE queue SET status = 'synced', last_error = NULL WHERE idempotency_key = ?",
                    (key,),
                )
                result["synced"] = int(result["synced"]) + 1
        return result

    def queue_rows(self) -> list[sqlite3.Row]:
        """Return queue rows in replay order."""
        with self._connect() as conn:
            return conn.execute("SELECT * FROM queue ORDER BY queue_order").fetchall()

    def pending_count(self) -> int:
        """Count mutations still waiting for replay."""
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS count FROM queue WHERE status = 'pending'").fetchone()
            return int(row["count"])

    def entity(self, entity_type: str, entity_id: str) -> dict[str, Any] | None:
        """Return the server-visible entity state."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM entities WHERE entity_type = ? AND entity_id = ?",
                (entity_type, entity_id),
            ).fetchone()
        if row is None:
            return None
        return {
            "entity_type": row["entity_type"],
            "entity_id": row["entity_id"],
            "payload": json.loads(row["payload"]),
            "version": int(row["version"]),
        }

    def conflict_rows(self) -> list[sqlite3.Row]:
        """Return conflicts recorded during reconciliation."""
        with self._connect() as conn:
            return conn.execute("SELECT * FROM conflicts ORDER BY conflict_id").fetchall()

    def applied_order(self) -> list[str]:
        """Return idempotency keys in server application order."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT idempotency_key FROM applied_operations ORDER BY applied_order"
            ).fetchall()
        return [str(row["idempotency_key"]) for row in rows]

    def simulate_online_write(self, entity_type: str, entity_id: str, payload: dict[str, Any]) -> None:
        """Advance server state directly, as another online client would."""
        encoded = json.dumps(payload, sort_keys=True)
        with self._connect() as conn:
            row = conn.execute(
                "SELECT version FROM entities WHERE entity_type = ? AND entity_id = ?",
                (entity_type, entity_id),
            ).fetchone()
            version = int(row["version"]) + 1 if row else 1
            conn.execute(
                """
                INSERT INTO entities (entity_type, entity_id, payload, version)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(entity_type, entity_id)
                DO UPDATE SET payload = excluded.payload, version = excluded.version
                """,
                (entity_type, entity_id, encoded, version),
            )
