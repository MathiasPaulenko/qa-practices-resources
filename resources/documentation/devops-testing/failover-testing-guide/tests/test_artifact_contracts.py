import csv
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
DATE = "2026-12-26"


def read_json(name):
    path = EVIDENCE / name
    assert path.exists(), f"missing evidence artifact: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(name):
    path = EVIDENCE / name
    assert path.exists(), f"missing evidence artifact: {path}"
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_postgres_failover_summary_has_application_boundary_metrics():
    summary = read_json(f"postgres-failover-drill-{DATE}.json")

    assert summary["schema"] == "qapractices.postgres-failover-drill.v1"
    assert summary["drill"]["result"] == "pass"
    assert summary["config"]["postgres_version"].startswith("15.")
    assert summary["measurement_model"] == [
        "failure injected",
        "application detected failure",
        "promotion started",
        "promotion completed",
        "first correct write",
        "standby rejoin completed",
        "failback started",
        "failback first correct write",
    ]

    metrics = summary["metrics"]
    for key in (
        "failure_to_application_detection_ms",
        "failure_to_promotion_completed_ms",
        "failure_to_first_correct_write_ms",
        "failback_to_first_correct_write_ms",
    ):
        assert metrics[key] > 0, key

    assert metrics["replication_lag_bytes_at_cutover"] > 0
    assert metrics["lost_committed_writes"] >= 1
    assert metrics["stale_read_window_ms"] > 0
    assert metrics["standby_rejoin_verified"] is True


def test_postgres_probe_log_proves_error_window_and_lost_committed_write():
    rows = read_csv(f"postgres-failover-probes-{DATE}.csv")
    assert len(rows) >= 40

    failures = [row for row in rows if row["status"] == "error"]
    successes = [row for row in rows if row["status"] == "success"]
    assert failures, "the drill never observed a user-visible write failure"
    assert len(successes) >= 30

    summary = read_json(f"postgres-failover-drill-{DATE}.json")
    lost = summary["data_loss"]["lost_probe_sequences"]
    assert lost, "forced replication lag should sacrifice at least one committed probe row"
    assert all(isinstance(seq, int) and seq > 0 for seq in lost)


def test_replication_read_log_shows_stale_reads_before_promotion():
    rows = read_csv(f"postgres-read-probes-{DATE}.csv")
    assert len(rows) >= 30

    stale = [row for row in rows if row.get("stale") == "true"]
    assert stale, "paused replay never produced a stale replica read"
    assert any(row["in_recovery"] == "true" for row in rows)
    assert any(row["in_recovery"] == "false" for row in rows)


def test_lb_failover_summary_has_healthcheck_and_backup_evidence():
    summary = read_json(f"lb-failover-drill-{DATE}.json")

    assert summary["schema"] == "qapractices.lb-failover-drill.v1"
    assert summary["drill"]["result"] == "pass"
    assert summary["config"]["haproxy"] == "3.0-alpine"
    assert summary["metrics"]["failure_to_first_error_ms"] > 0
    assert summary["metrics"]["failure_to_first_backup_success_ms"] > 0
    assert summary["metrics"]["failback_to_primary_success_ms"] > 0
    assert summary["metrics"]["user_visible_errors"] >= 1


def test_lb_probe_log_shows_active_passive_transition_and_return():
    rows = read_csv(f"lb-failover-probes-{DATE}.csv")
    assert len(rows) >= 40

    bodies = {row["backend"] for row in rows if row["status"] == "200"}
    assert bodies == {"backend-a", "backend-b"}
    first_b = next(i for i, row in enumerate(rows) if row["backend"] == "backend-b")
    assert any(row["backend"] == "backend-a" for row in rows[:first_b])
    assert any(row["backend"] == "backend-a" for row in rows[first_b:])


def test_visualization_cites_the_measured_data_source():
    svg = (ROOT / "artifacts" / f"postgres-failover-timeline-{DATE}.svg").read_text(encoding="utf-8")
    assert "postgres-failover-probes" in svg
    assert "first correct write" in svg
    assert "failure injected" in svg
    assert "<svg" in svg


def test_replication_lag_sql_example_executes_on_postgresql_15():
    container = "failover-sql-example-test"
    subprocess.run(["docker", "rm", "-f", container], capture_output=True, check=False)
    subprocess.run(
        [
            "docker",
            "run",
            "-d",
            "--name",
            container,
            "-e",
            "POSTGRES_PASSWORD=postgres",
            "postgres:15-bookworm",
        ],
        capture_output=True,
        check=True,
    )
    try:
        deadline = time.time() + 30
        while time.time() < deadline:
            ready = subprocess.run(
                [
                    "docker",
                    "exec",
                    container,
                    "psql",
                    "-U",
                    "postgres",
                    "-d",
                    "postgres",
                    "-X",
                    "-q",
                    "-c",
                    "SELECT 1",
                ],
                capture_output=True,
                check=False,
            )
            if ready.returncode == 0:
                break
            time.sleep(0.25)
        else:
            raise AssertionError("PostgreSQL test container did not become ready")

        query = (ROOT / "postgres" / "replication-lag.sql").read_text(encoding="utf-8")
        result = subprocess.run(
            [
                "docker",
                "exec",
                container,
                "psql",
                "-U",
                "postgres",
                "-d",
                "postgres",
                "-X",
                "-q",
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                query,
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert re.search(r"(?<![A-Za-z0-9_])lag_bytes(?![A-Za-z0-9_])", result.stdout)
    finally:
        subprocess.run(["docker", "rm", "-f", container], capture_output=True, check=False)


def test_consistency_visualization_cites_write_and_read_sources():
    svg = (ROOT / "artifacts" / f"postgres-consistency-evidence-{DATE}.svg").read_text(encoding="utf-8")
    assert "postgres-failover-probes" in svg
    assert "postgres-read-probes" in svg
    assert "postgres-failover-drill" in svg
    assert "committed probes 13-23" in svg
    assert "<svg" in svg

    mobile = (ROOT / "artifacts" / f"postgres-consistency-evidence-mobile-{DATE}.svg").read_text(encoding="utf-8")
    assert 'width="380"' in mobile
    assert "postgres write/read probe CSVs" in mobile


def test_lb_transition_visualization_cites_measured_sources():
    svg = (ROOT / "artifacts" / f"lb-backend-transition-{DATE}.svg").read_text(encoding="utf-8")
    assert "lb-failover-probes" in svg
    assert "lb-failover-drill" in svg
    assert "first backup success" in svg
    assert "HTTP error" in svg
    assert "<svg" in svg

    mobile = (ROOT / "artifacts" / f"lb-backend-transition-mobile-{DATE}.svg").read_text(encoding="utf-8")
    assert 'width="380"' in mobile
    assert "first error, backup success and failback" in mobile


def test_reproduction_evidence_repeats_the_core_failover_invariants():
    postgres = read_json("postgres-failover-drill-2026-12-27.json")
    metrics = postgres["metrics"]
    assert postgres["drill"]["result"] == "pass"
    assert metrics["replication_lag_bytes_at_cutover"] > 0
    assert metrics["lost_committed_writes"] >= 1
    assert metrics["stale_read_window_ms"] > 0
    assert metrics["failure_to_first_correct_write_ms"] > metrics["failure_to_promotion_completed_ms"]
    assert metrics["standby_rejoin_verified"] is True

    lb = read_json("lb-failover-drill-2026-12-27.json")
    assert lb["drill"]["result"] == "pass"
    assert lb["metrics"]["failure_to_first_error_ms"] > 0
    assert lb["metrics"]["failure_to_first_backup_success_ms"] > 0
    assert lb["metrics"]["failback_to_primary_success_ms"] > 0
    assert lb["metrics"]["user_visible_errors"] >= 1


def test_terminal_capture_manifest_and_video_prove_a_green_reproduction_run():
    manifest = read_json("failover-terminal-capture-2026-12-27.json")
    assert manifest["artifactType"] == "failover-terminal-capture"
    assert manifest["captureDate"] == "2026-12-27"
    assert manifest["exitCodesMatchExpectations"] is True
    assert len(manifest["segments"]) == 3
    assert all(segment["exitCode"] == 0 for segment in manifest["segments"])
    assert any("postgres_failover_drill.py" in command for command in manifest["commands"])
    assert any("lb_failover_drill.py" in command for command in manifest["commands"])
    assert any("test_artifact_contracts.py" in command for command in manifest["commands"])

    output_lines = [str(line["text"]) for line in manifest["lines"]]
    assert any("event promotion_completed" in line for line in output_lines)
    assert any("event backend_a_failure_injected" in line for line in output_lines)
    assert any("passed" in line for line in output_lines)
    assert sum("[capture] exit 0 (expected 0)" in line for line in output_lines) == 3

    video = manifest["video"]
    mp4_path = ROOT / "artifacts" / "failover-terminal-run-2026-12-27.mp4"
    assert mp4_path.exists()
    assert video["codec"] == "h264"
    assert video["width"] == 960
    assert video["height"] == 540
    assert video["pixFmt"] == "yuv420p"
    assert 10 <= video["durationSeconds"] <= 60
    assert video["bytes"] == mp4_path.stat().st_size
    assert video["sha256"] == hashlib.sha256(mp4_path.read_bytes()).hexdigest()

    probed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=codec_name,width,height,pix_fmt",
            "-of",
            "json",
            str(mp4_path),
        ],
        text=True,
        capture_output=True,
        check=True,
    )
    stream = json.loads(probed.stdout)["streams"][0]
    assert stream["codec_name"] == "h264"
    assert int(stream["width"]) == 960
    assert int(stream["height"]) == 540
    assert stream["pix_fmt"] == "yuv420p"
