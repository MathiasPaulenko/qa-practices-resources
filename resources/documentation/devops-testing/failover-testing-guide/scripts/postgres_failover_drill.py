#!/usr/bin/env python3
"""Run a disposable PostgreSQL failover drill and write measurable evidence."""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POSTGRES_DIR = ROOT / "postgres"
import sys as _sys

_sys.path.insert(0, str(ROOT / "scripts"))
from evidence_output import resolve_subdir  # noqa: E402

# canonical outputs live in evidence/; reproduction runs write to runs/<timestamp>/evidence
# unless --write-canonical explicitly requests the maintenance overwrite
EVIDENCE_DIR = resolve_subdir("evidence", "--write-canonical" in _sys.argv)
IMAGE = "postgres:15-bookworm"
NETWORK = "failover-lab-net"
PRIMARY = "failover-pg-primary"
REPLICA = "failover-pg-replica"
PROBE = "failover-pg-probe"
PRIMARY_VOLUME = "failover-lab-primary-data"
REPLICA_VOLUME = "failover-lab-replica-data"
ARTIFACT_VOLUME = "failover-lab-artifacts"


def utc_now() -> tuple[float, str]:
    now = time.time()
    stamp = datetime.fromtimestamp(now, UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return now, stamp


def run(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, text=True, capture_output=True, check=False)
    if check and result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"command failed ({result.returncode}): {' '.join(args)}\n{detail}")
    return result


def docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return run(["docker", *args], check=check)


def sql(container: str, statement: str, *, database: str = "appdb") -> str:
    result = docker(
        "exec",
        container,
        "psql",
        "-U",
        "postgres",
        "-d",
        database,
        "-X",
        "-q",
        "-t",
        "-A",
        "-c",
        statement,
    )
    return result.stdout.strip()


def wait_pg(container: str, timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        ready = docker("exec", container, "pg_isready", "-U", "postgres", "-d", "appdb", check=False)
        if ready.returncode == 0:
            return
        time.sleep(0.25)
    raise TimeoutError(f"{container} did not become ready")


def wait_tcp(host: str, timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        ready = docker(
            "run",
            "--rm",
            "--network",
            NETWORK,
            IMAGE,
            "pg_isready",
            "-h",
            host,
            "-U",
            "postgres",
            "-d",
            "appdb",
            "-t",
            "1",
            check=False,
        )
        if ready.returncode == 0:
            return
        time.sleep(0.25)
    raise TimeoutError(f"{host} did not accept TCP connections")


def wait_not_in_recovery(container: str, timeout: float = 15.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if sql(container, "SELECT pg_is_in_recovery();") == "f":
                return
        except RuntimeError:
            pass
        time.sleep(0.25)
    raise TimeoutError(f"{container} did not leave recovery")


def cleanup() -> None:
    docker("rm", "-f", PRIMARY, REPLICA, PROBE, check=False)
    docker("volume", "rm", PRIMARY_VOLUME, REPLICA_VOLUME, ARTIFACT_VOLUME, check=False)
    docker("network", "rm", NETWORK, check=False)


def basebackup(*, upstream: str, volume: str, slot: str, application_name: str) -> None:
    host_pg = str(POSTGRES_DIR).replace("\\", "/")
    docker(
        "run",
        "--rm",
        "--network",
        NETWORK,
        "-e",
        "PGPASSWORD=replicator-pass",
        "-e",
        f"UPSTREAM_HOST={upstream}",
        "-e",
        f"SLOT_NAME={slot}",
        "-e",
        f"APPLICATION_NAME={application_name}",
        "-v",
        f"{volume}:/var/lib/postgresql/data",
        "-v",
        f"{host_pg}:/lab:ro",
        IMAGE,
        "bash",
        "/lab/basebackup-replica.sh",
    )


def copy_probe_outputs(datestamp: str) -> tuple[Path, Path]:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    write_out = EVIDENCE_DIR / f"postgres-failover-probes-{datestamp}.csv"
    read_out = EVIDENCE_DIR / f"postgres-read-probes-{datestamp}.csv"
    for name, target in (
        ("postgres-failover-probes.csv", write_out),
        ("postgres-read-probes.csv", read_out),
    ):
        docker("cp", f"{PROBE}:/artifacts/{name}", str(target))
    return write_out, read_out


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def ms_between(start: float, end: float) -> int:
    return max(0, round((end - start) * 1000))


def enrich_reads(
    probe_rows: list[dict[str, str]], replica_rows: list[dict[str, str]]
) -> tuple[list[dict[str, str]], float | None]:
    committed: list[tuple[float, int]] = []
    for row in probe_rows:
        if row["status"] == "success" and row.get("probe_seq"):
            committed.append((float(row["ts_epoch"]), int(row["probe_seq"])))
    committed.sort()

    first_stale: float | None = None
    for row in replica_rows:
        row["stale"] = "false"
        raw_in_recovery = row.get("in_recovery", "")
        row["in_recovery"] = {"t": "true", "f": "false"}.get(raw_in_recovery, raw_in_recovery)
        if row["status"] != "success" or raw_in_recovery != "t":
            continue
        ts = float(row["ts_epoch"])
        visible = int(row["max_visible_seq"] or 0)
        committed_before = [seq for row_ts, seq in committed if row_ts <= ts]
        if committed_before and visible < max(committed_before):
            row["stale"] = "true"
            if first_stale is None:
                first_stale = ts
    return replica_rows, first_stale


def build_summary(
    *,
    datestamp: str,
    events: list[dict[str, object]],
    probe_rows: list[dict[str, str]],
    replica_rows: list[dict[str, str]],
    first_stale: float | None,
    lag_bytes: int,
    lost_sequences: list[int],
    postgres_version: str,
    rejoin_verified: bool,
    elapsed_seconds: float,
) -> dict[str, object]:
    event_times = {str(item["name"]): float(item["ts_epoch"]) for item in events}
    failure = event_times["failure_injected"]
    promotion_completed = event_times["promotion_completed"]
    failback_started = event_times["failback_started"]
    failback_completed = event_times["failback_promotion_completed"]

    first_degraded = next(
        (
            row
            for row in probe_rows
            if float(row["ts_epoch"]) >= failure
            and (row["status"] == "error" or int(row["latency_ms"] or 0) >= 1000)
        ),
        None,
    )
    first_correct = next(
        (row for row in probe_rows if row["status"] == "success" and float(row["ts_epoch"]) >= promotion_completed),
        None,
    )
    failback_correct = next(
        (row for row in probe_rows if row["status"] == "success" and float(row["ts_epoch"]) >= failback_completed),
        None,
    )
    if not first_degraded or not first_correct or not failback_correct:
        raise RuntimeError("probe log does not contain the required failover/failback transitions")

    successes_before = sorted(
        int(row["probe_seq"])
        for row in probe_rows
        if row["status"] == "success" and row.get("probe_seq") and float(row["ts_epoch"]) < failure
    )
    stale_window = ms_between(first_stale, promotion_completed) if first_stale is not None else 0

    return {
        "schema": "qapractices.postgres-failover-drill.v1",
        "drill": {
            "date": datestamp,
            "result": "pass",
            "elapsed_seconds": round(elapsed_seconds, 3),
            "environment": "Docker Desktop on Windows; disposable containers on an isolated bridge network",
        },
        "config": {
            "postgres_image": IMAGE,
            "postgres_version": postgres_version,
            "write_probe_interval_ms": 250,
            "write_probe_timeout_ms": 4000,
            "read_probe_interval_ms": 300,
            "promotion_delay_ms": 1500,
            "client_failover": "libpq host=failover-pg-primary,failover-pg-replica target_session_attrs=read-write",
            "replication_partition": "primary_conninfo cleared on the standby before cutover",
        },
        "measurement_model": [
            "failure injected",
            "application detected failure",
            "promotion started",
            "promotion completed",
            "first correct write",
            "standby rejoin completed",
            "failback started",
            "failback first correct write",
        ],
        "events": events,
        "metrics": {
            "failure_to_application_detection_ms": ms_between(failure, float(first_degraded["ts_epoch"])),
            "failure_to_promotion_completed_ms": ms_between(failure, promotion_completed),
            "failure_to_first_correct_write_ms": ms_between(failure, float(first_correct["ts_epoch"])),
            "promotion_to_first_correct_write_ms": ms_between(
                promotion_completed, float(first_correct["ts_epoch"])
            ),
            "failback_to_first_correct_write_ms": ms_between(
                failback_started, float(failback_correct["ts_epoch"])
            ),
            "replication_lag_bytes_at_cutover": lag_bytes,
            "stale_read_window_ms": stale_window,
            "lost_committed_writes": len(lost_sequences),
            "standby_rejoin_verified": rejoin_verified,
            "successful_writes_before_cutover": len(successes_before),
            "write_errors_before_recovery": sum(
                1
                for row in probe_rows
                if failure <= float(row["ts_epoch"]) < float(first_correct["ts_epoch"]) and row["status"] == "error"
            ),
            "write_attempts_over_1s_before_recovery": sum(
                1
                for row in probe_rows
                if failure <= float(row["ts_epoch"]) < float(first_correct["ts_epoch"]) and int(row["latency_ms"] or 0) >= 1000
            ),
        },
        "data_loss": {
            "lost_probe_sequences": lost_sequences,
            "committed_before_cutover": successes_before,
            "explanation": "The standby was deliberately partitioned before cutover. Committed writes after the partition did not reach it, so promotion sacrificed those probe rows.",
        },
        "artifacts": {
            "write_probe_csv": f"postgres-failover-probes-{datestamp}.csv",
            "read_probe_csv": f"postgres-read-probes-{datestamp}.csv",
        },
    }


def stop_walreceiver() -> None:
    sql(REPLICA, "ALTER SYSTEM SET primary_conninfo = '';")
    sql(REPLICA, "SELECT pg_reload_conf();")
    sql(REPLICA, "SELECT pg_terminate_backend(pid) FROM pg_stat_wal_receiver;")
    deadline = time.time() + 10
    while time.time() < deadline:
        count = sql(PRIMARY, "SELECT count(*) FROM pg_stat_replication;")
        if count == "0":
            return
        time.sleep(0.25)
    raise TimeoutError("walreceiver did not stop after clearing primary_conninfo")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=datetime.now(UTC).date().isoformat())
    parser.add_argument("--keep", action="store_true", help="keep Docker resources for inspection")
    args = parser.parse_args()

    started = time.time()
    version_output = docker("run", "--rm", IMAGE, "postgres", "--version").stdout.strip()
    version_match = re.search(r"PostgreSQL\) ([0-9.]+)", version_output)
    postgres_version = version_match.group(1) if version_match else version_output
    events: list[dict[str, object]] = []

    def event(name: str, **extra: object) -> None:
        epoch, stamp = utc_now()
        events.append({"name": name, "ts_epoch": epoch, "ts_utc": stamp, **extra})
        suffix = f" {json.dumps(extra, sort_keys=True, separators=(',', ':'))}" if extra else ""
        print(f"[{stamp}] event {name}{suffix}", flush=True)

    try:
        cleanup()
        docker("network", "create", NETWORK)
        docker("volume", "create", PRIMARY_VOLUME)
        docker("volume", "create", REPLICA_VOLUME)
        docker("volume", "create", ARTIFACT_VOLUME)

        host_init = str(POSTGRES_DIR / "init-primary.sh").replace("\\", "/")
        docker(
            "run",
            "-d",
            "--name",
            PRIMARY,
            "--network",
            NETWORK,
            "-e",
            "POSTGRES_PASSWORD=postgres",
            "-e",
            "POSTGRES_DB=appdb",
            "-v",
            f"{PRIMARY_VOLUME}:/var/lib/postgresql/data",
            "-v",
            f"{host_init}:/docker-entrypoint-initdb.d/init-primary.sh:ro",
            IMAGE,
            "-c",
            "wal_level=replica",
            "-c",
            "max_wal_senders=10",
            "-c",
            "max_replication_slots=10",
            "-c",
            "hot_standby=on",
        )
        wait_pg(PRIMARY)
        wait_tcp(PRIMARY)
        event("primary_ready")

        basebackup(upstream=PRIMARY, volume=REPLICA_VOLUME, slot="replica_slot", application_name="replica")
        docker(
            "run",
            "-d",
            "--name",
            REPLICA,
            "--network",
            NETWORK,
            "-v",
            f"{REPLICA_VOLUME}:/var/lib/postgresql/data",
            IMAGE,
            "-c",
            "hot_standby=on",
        )
        wait_pg(REPLICA)
        wait_tcp(REPLICA)
        event("replica_streaming")

        docker(
            "run",
            "-d",
            "--name",
            PROBE,
            "--network",
            NETWORK,
            "-v",
            f"{ARTIFACT_VOLUME}:/artifacts",
            IMAGE,
            "bash",
            "-c",
            "sleep infinity",
        )
        for script in ("write-probe.sh", "read-probe.sh"):
            docker("cp", str(POSTGRES_DIR / script), f"{PROBE}:/tmp/{script}")

        probe_seconds = 40
        write_dsn = (
            "host=failover-pg-primary,failover-pg-replica port=5432,5432 dbname=appdb "
            "user=probe password=probe-pass target_session_attrs=read-write connect_timeout=1"
        )
        read_dsn = "host=failover-pg-replica dbname=appdb user=probe password=probe-pass connect_timeout=1"
        docker(
            "exec",
            "-d",
            "-e",
            f"PROBE_DSN={write_dsn}",
            "-e",
            f"DURATION_SECONDS={probe_seconds}",
            PROBE,
            "bash",
            "/tmp/write-probe.sh",
        )
        docker(
            "exec",
            "-d",
            "-e",
            f"PROBE_DSN={read_dsn}",
            "-e",
            f"DURATION_SECONDS={probe_seconds}",
            PROBE,
            "bash",
            "/tmp/read-probe.sh",
        )
        event("probes_started")

        time.sleep(3)
        event("replication_partition_started")
        stop_walreceiver()
        time.sleep(2.5)

        replay_lsn = sql(REPLICA, "SELECT pg_last_wal_replay_lsn()::text;")
        lag_output = sql(PRIMARY, f"SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), '{replay_lsn}');")
        lag_bytes = int(lag_output)
        event("replication_lag_measured", lag_bytes=lag_bytes, replay_lsn=replay_lsn)

        event("failure_injected")
        docker("stop", "-t", "0", PRIMARY)
        time.sleep(1.5)
        event("promotion_started")
        docker("exec", "-u", "postgres", REPLICA, "pg_ctl", "promote", "-D", "/var/lib/postgresql/data")
        wait_not_in_recovery(REPLICA)
        event("promotion_completed")

        time.sleep(7)
        post_promotion_sequences = {
            int(value)
            for value in sql(REPLICA, "SELECT seq FROM failover_probe;").splitlines()
            if value.strip().isdigit()
        }

        event("rejoin_rebuild_started")
        basebackup(
            upstream=REPLICA,
            volume=PRIMARY_VOLUME,
            slot="rejoin_slot",
            application_name="rejoined-primary",
        )
        docker("start", PRIMARY)
        wait_pg(PRIMARY)
        wait_tcp(PRIMARY)
        rejoin_verified = False
        deadline = time.time() + 15
        while time.time() < deadline:
            rows = sql(REPLICA, "SELECT application_name FROM pg_stat_replication;")
            if "rejoined-primary" in rows.splitlines():
                rejoin_verified = True
                break
            time.sleep(0.5)
        event("standby_rejoin_completed", verified=rejoin_verified)

        event("failback_started")
        docker("stop", "-t", "2", REPLICA)
        event("failback_promotion_started")
        docker("exec", "-u", "postgres", PRIMARY, "pg_ctl", "promote", "-D", "/var/lib/postgresql/data")
        wait_not_in_recovery(PRIMARY)
        event("failback_promotion_completed")
        time.sleep(8)
        event("drill_complete")

        write_path, read_path = copy_probe_outputs(args.date)
        probe_rows = read_rows(write_path)
        replica_rows = read_rows(read_path)
        replica_rows, first_stale = enrich_reads(probe_rows, replica_rows)
        write_rows(read_path, replica_rows)

        failure_time = next(float(item["ts_epoch"]) for item in events if item["name"] == "failure_injected")
        committed_before = sorted(
            int(row["probe_seq"])
            for row in probe_rows
            if row["status"] == "success" and row.get("probe_seq") and float(row["ts_epoch"]) < failure_time
        )
        lost_sequences = [seq for seq in committed_before if seq not in post_promotion_sequences]

        summary = build_summary(
            datestamp=args.date,
            events=events,
            probe_rows=probe_rows,
            replica_rows=replica_rows,
            first_stale=first_stale,
            lag_bytes=lag_bytes,
            lost_sequences=lost_sequences,
            postgres_version=postgres_version,
            rejoin_verified=rejoin_verified,
            elapsed_seconds=time.time() - started,
        )
        summary_path = EVIDENCE_DIR / f"postgres-failover-drill-{args.date}.json"
        summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {summary_path}")
        print(json.dumps(summary["metrics"], indent=2))
        if not "--write-canonical" in _sys.argv:
            sys.path.insert(0, str(ROOT / "scripts"))
            from evidence_output import compare_json_leaves

            print()
            print(f"reproduction written under {EVIDENCE_DIR.relative_to(ROOT)} — canonical evidence untouched")
            print("comparison vs canonical evidence:")
            canonical_dir = ROOT / "evidence"
            for written in sorted(EVIDENCE_DIR.glob("*.json")):
                prefix = written.name.rsplit("-", 1)[0]
                candidates = sorted(canonical_dir.glob(prefix + "-*.json"))
                if not candidates:
                    print(f"  {written.name}: no canonical counterpart")
                    continue
                print(f"  {written.name} vs canonical {candidates[-1].name}:")
                compare_json_leaves(written, candidates[-1], written.name)
        else:
            print("canonical evidence overwritten (--write-canonical); no comparison to report")
        return 0
    finally:
        if not args.keep:
            cleanup()


if __name__ == "__main__":
    sys.exit(main())
