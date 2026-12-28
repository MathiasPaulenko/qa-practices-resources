#!/usr/bin/env python3
"""Run an active/passive HTTP failover drill behind HAProxy."""

from __future__ import annotations

import argparse
import csv
import http.client
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAPROXY_DIR = ROOT / "haproxy"
import sys as _sys

_sys.path.insert(0, str(ROOT / "scripts"))
from evidence_output import resolve_subdir  # noqa: E402

# canonical outputs live in evidence/; reproduction runs write to runs/<timestamp>/evidence
# unless --write-canonical explicitly requests the maintenance overwrite
EVIDENCE_DIR = resolve_subdir("evidence", "--write-canonical" in _sys.argv)
NETWORK = "failover-lb-net"
BACKEND_A = "failover-backend-a"
BACKEND_B = "failover-backend-b"
PROXY = "failover-haproxy"
HAPROXY_IMAGE = "haproxy:3.0-alpine"
NGINX_IMAGE = "nginx:1.27-alpine"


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


def cleanup() -> None:
    docker("rm", "-f", BACKEND_A, BACKEND_B, PROXY, check=False)
    docker("network", "rm", NETWORK, check=False)


def host_path(path: Path) -> str:
    return str(path).replace("\\", "/")


def start_backend(name: str, content_dir: Path) -> None:
    docker(
        "run",
        "-d",
        "--name",
        name,
        "--network",
        NETWORK,
        "--network-alias",
        "backend-a" if name == BACKEND_A else "backend-b",
        "-v",
        f"{host_path(content_dir / 'index.html')}:/usr/share/nginx/html/index.html:ro",
        NGINX_IMAGE,
    )


def start_proxy(port: int) -> None:
    docker(
        "run",
        "-d",
        "--name",
        PROXY,
        "--network",
        NETWORK,
        "-p",
        f"{port}:8080",
        "-v",
        f"{host_path(HAPROXY_DIR / 'haproxy.cfg')}:/usr/local/etc/haproxy/haproxy.cfg:ro",
        HAPROXY_IMAGE,
    )


def poll(url: str, seq: int) -> dict[str, object]:
    start = time.time()
    request = urllib.request.Request(url, headers={"Connection": "close", "User-Agent": "failover-probe/1.0"})
    status = 0
    backend = ""
    error = ""
    try:
        with urllib.request.urlopen(request, timeout=0.6) as response:
            status = response.status
            body = response.read(64).decode("utf-8", errors="replace").strip()
            if body in {"backend-a", "backend-b"}:
                backend = body
    except urllib.error.HTTPError as exc:
        status = exc.code
        error = f"HTTP {exc.code}"
    except urllib.error.URLError as exc:
        error = str(exc.reason)
    except (TimeoutError, http.client.RemoteDisconnected, ConnectionError) as exc:
        error = exc.__class__.__name__
    end = time.time()
    epoch, stamp = utc_now()
    return {
        "seq": seq,
        "ts_epoch": f"{epoch:.6f}",
        "ts_utc": stamp,
        "status": str(status),
        "latency_ms": str(round((end - start) * 1000)),
        "backend": backend,
        "error": error.replace(",", ";"),
    }


def ms_between(start: float, end: float) -> int:
    return max(0, round((end - start) * 1000))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=datetime.now(UTC).date().isoformat())
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()

    events: list[dict[str, object]] = []

    def event(name: str, **extra: object) -> None:
        epoch, stamp = utc_now()
        events.append({"name": name, "ts_epoch": epoch, "ts_utc": stamp, **extra})
        suffix = f" {json.dumps(extra, sort_keys=True, separators=(',', ':'))}" if extra else ""
        print(f"[{stamp}] event {name}{suffix}", flush=True)

    started = time.time()
    try:
        cleanup()
        docker("network", "create", NETWORK)
        start_backend(BACKEND_A, HAPROXY_DIR / "backend-a")
        start_backend(BACKEND_B, HAPROXY_DIR / "backend-b")
        start_proxy(args.port)
        url = f"http://127.0.0.1:{args.port}/"

        deadline = time.time() + 15
        while time.time() < deadline:
            probe = poll(url, 0)
            if probe["status"] == "200" and probe["backend"] == "backend-a":
                break
            time.sleep(0.25)
        else:
            raise TimeoutError("HAProxy did not expose backend-a as healthy")
        event("proxy_ready")

        rows: list[dict[str, object]] = []
        seq = 0
        drill_start = time.time()
        failure_done = False
        restart_done = False
        while time.time() - drill_start < 17:
            elapsed = time.time() - drill_start
            if not failure_done and elapsed >= 2:
                event("backend_a_failure_injected")
                docker("stop", "-t", "0", BACKEND_A)
                failure_done = True
            if not restart_done and elapsed >= 11:
                event("backend_a_restart_started")
                docker("start", BACKEND_A)
                event("backend_a_restart_completed")
                restart_done = True

            seq += 1
            rows.append(poll(url, seq))
            time.sleep(0.1)
        event("drill_complete")

        EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        csv_path = EVIDENCE_DIR / f"lb-failover-probes-{args.date}.csv"
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

        event_times = {str(item["name"]): float(item["ts_epoch"]) for item in events}
        failure = event_times["backend_a_failure_injected"]
        restart = event_times["backend_a_restart_started"]
        first_error = next(
            (row for row in rows if float(row["ts_epoch"]) >= failure and row["status"] != "200"),
            None,
        )
        first_backup = next(
            (
                row
                for row in rows
                if float(row["ts_epoch"]) >= failure and row["status"] == "200" and row["backend"] == "backend-b"
            ),
            None,
        )
        first_return = next(
            (
                row
                for row in rows
                if float(row["ts_epoch"]) >= restart and row["status"] == "200" and row["backend"] == "backend-a"
            ),
            None,
        )
        if not first_error or not first_backup or not first_return:
            raise RuntimeError("probe log does not contain the expected error, backup and failback transitions")

        summary = {
            "schema": "qapractices.lb-failover-drill.v1",
            "drill": {
                "date": args.date,
                "result": "pass",
                "elapsed_seconds": round(time.time() - started, 3),
                "environment": "Docker Desktop on Windows; HAProxy active/passive pair on an isolated bridge network",
            },
            "config": {
                "haproxy": "3.0-alpine",
                "haproxy_version": "3.0.33",
                "nginx": "1.27-alpine",
                "nginx_version": "1.27.5",
                "check_interval_ms": 500,
                "fall": 2,
                "rise": 1,
                "retries": 0,
                "probe_interval_ms": 100,
            },
            "events": events,
            "metrics": {
                "failure_to_first_error_ms": ms_between(failure, float(first_error["ts_epoch"])),
                "failure_to_first_backup_success_ms": ms_between(failure, float(first_backup["ts_epoch"])),
                "failback_to_primary_success_ms": ms_between(restart, float(first_return["ts_epoch"])),
                "user_visible_errors": sum(
                    1
                    for row in rows
                    if failure <= float(row["ts_epoch"]) < float(first_backup["ts_epoch"]) and row["status"] != "200"
                ),
                "backup_status_at_first_success": int(first_backup["status"]),
            },
            "artifacts": {"probe_csv": f"lb-failover-probes-{args.date}.csv"},
        }
        json_path = EVIDENCE_DIR / f"lb-failover-drill-{args.date}.json"
        json_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {json_path}")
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
