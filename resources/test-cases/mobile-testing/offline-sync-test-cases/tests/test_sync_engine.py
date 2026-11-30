import pytest

from sync_engine import PayloadTooLargeError, SyncEngine


def enqueue_note(engine: SyncEngine, key: str, text: str, *, version: int = 0, client_time: int = 100) -> None:
    assert engine.enqueue(
        idempotency_key=key,
        entity_type="note",
        entity_id="note-1",
        action="upsert",
        payload={"text": text},
        base_version=version,
        client_time=client_time,
    )


def test_tc_sync_001_offline_write_survives_restart(tmp_path):
    db = tmp_path / "sync.db"
    engine = SyncEngine(db)
    enqueue_note(engine, "op-001", "draft created offline")

    restarted = SyncEngine(db)

    rows = restarted.queue_rows()
    assert restarted.pending_count() == 1
    assert rows[0]["idempotency_key"] == "op-001"
    assert rows[0]["status"] == "pending"


def test_tc_sync_002_fifo_replay_preserves_order(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    enqueue_note(engine, "op-first", "first")
    engine.enqueue(
        idempotency_key="op-second",
        entity_type="note",
        entity_id="note-2",
        action="upsert",
        payload={"text": "second"},
        base_version=0,
        client_time=101,
    )

    result = engine.sync_once()

    assert result["synced"] == 2
    assert engine.applied_order() == ["op-first", "op-second"]


def test_tc_sync_003_duplicate_retry_is_applied_once(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    enqueue_note(engine, "op-duplicate", "same mutation")
    assert engine.sync_once()["synced"] == 1

    assert engine.enqueue(
        idempotency_key="op-duplicate",
        entity_type="note",
        entity_id="note-1",
        action="upsert",
        payload={"text": "same mutation"},
        base_version=0,
        client_time=100,
    ) is False
    with engine._connect() as conn:
        conn.execute("UPDATE queue SET status = 'pending' WHERE idempotency_key = 'op-duplicate'")

    result = engine.sync_once()

    assert result["deduplicated"] == 1
    assert engine.applied_order() == ["op-duplicate"]
    assert engine.entity("note", "note-1")["version"] == 1


def test_tc_sync_004_stale_edit_is_flagged_as_conflict(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    enqueue_note(engine, "op-stale", "offline edit", version=0)
    engine.simulate_online_write("note", "note-1", {"text": "online winner"})

    result = engine.sync_once()

    assert result["conflicts"] == 1
    conflicts = engine.conflict_rows()
    assert len(conflicts) == 1
    assert conflicts[0]["reason"] == "server version advanced while the client was offline"
    assert engine.entity("note", "note-1")["payload"]["text"] == "online winner"


def test_tc_sync_005_transient_failure_retries_without_reordering(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    enqueue_note(engine, "op-fails-once", "retry me")
    engine.enqueue(
        idempotency_key="op-after",
        entity_type="note",
        entity_id="note-2",
        action="upsert",
        payload={"text": "after"},
        base_version=0,
        client_time=101,
    )

    first = engine.sync_once(fail_keys={"op-fails-once"})
    second = engine.sync_once()

    assert first["error"] == "transient_failure"
    assert first["synced"] == 0
    assert second["synced"] == 2
    assert engine.applied_order() == ["op-fails-once", "op-after"]


def test_tc_sync_006_partial_batch_stops_at_first_failure(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    enqueue_note(engine, "op-a", "first")
    engine.enqueue(
        idempotency_key="op-b",
        entity_type="note",
        entity_id="note-2",
        action="upsert",
        payload={"text": "second"},
        base_version=0,
        client_time=101,
    )

    result = engine.sync_once(fail_keys={"op-a"})

    assert result["synced"] == 0
    assert engine.pending_count() == 2
    assert engine.entity("note", "note-2") is None


def test_tc_sync_007_oversized_payload_is_rejected_before_queueing(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db", max_payload_bytes=64)

    with pytest.raises(PayloadTooLargeError):
        engine.enqueue(
            idempotency_key="op-too-large",
            entity_type="attachment",
            entity_id="attachment-1",
            action="upsert",
            payload={"blob": "x" * 200},
            base_version=0,
            client_time=100,
        )

    assert engine.pending_count() == 0


def test_tc_sync_008_expired_token_retains_queue_for_reauthentication(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    enqueue_note(engine, "op-auth", "needs fresh token")

    result = engine.sync_once(token_valid=False)

    assert result["error"] == "token_expired"
    assert result["synced"] == 0
    assert engine.pending_count() == 1
    assert engine.entity("note", "note-1") is None


def test_tc_sync_009_clock_skew_does_not_decide_write_order(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    enqueue_note(engine, "op-clock", "client clock is wrong", client_time=999999999)

    result = engine.sync_once()

    assert result["synced"] == 1
    assert engine.entity("note", "note-1")["version"] == 1
    assert engine.applied_order() == ["op-clock"]


def test_tc_sync_010_two_device_conflict_never_silently_overwrites(tmp_path):
    engine = SyncEngine(tmp_path / "sync.db")
    engine.enqueue(
        idempotency_key="device-a-edit",
        entity_type="note",
        entity_id="shared-note",
        action="upsert",
        payload={"text": "device A offline edit"},
        base_version=0,
        client_time=100,
    )
    engine.simulate_online_write("note", "shared-note", {"text": "device B online edit"})

    result = engine.sync_once()

    entity = engine.entity("note", "shared-note")
    assert result["conflicts"] == 1
    assert entity["payload"]["text"] == "device B online edit"
    assert engine.conflict_rows()[0]["client_payload"]
