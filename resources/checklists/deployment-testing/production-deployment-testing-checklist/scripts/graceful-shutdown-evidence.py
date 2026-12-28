#!/usr/bin/env python3
"""Capture a real SIGTERM graceful-shutdown trace using a threaded HTTP server."""
import argparse
import json
import os
import platform
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def timestamp_ms(epoch, origin):
    return round((epoch - origin) * 1000, 3)


def runtime_environment():
    container = " Docker container" if Path("/.dockerenv").exists() else ""
    return f"{platform.system()} {platform.release()}{container}"


def run_server(port, delay, log_path):
    shutdown_event = threading.Event()
    events = []

    def add(event):
        events.append({"event": event, "epoch": time.time()})

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):
            return

        def send_json(self, status, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path.startswith("/slow"):
                add("slow_start")
                time.sleep(delay)
                add("slow_complete")
                self.send_json(200, {"status": "drained"})
            elif self.path.startswith("/health"):
                if shutdown_event.is_set():
                    add("health_rejected")
                    self.send_json(503, {"status": "shutting_down"})
                else:
                    self.send_json(200, {"status": "healthy"})
            else:
                self.send_json(404, {"error": "not found"})

    class GracefulThreadingHTTPServer(ThreadingHTTPServer):
        daemon_threads = False
        block_on_close = True

    server = GracefulThreadingHTTPServer(("127.0.0.1", port), Handler)

    def handle_sigterm(signum, frame):
        add("sigterm_received")
        shutdown_event.set()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, handle_sigterm)
    add("server_ready")
    server.serve_forever(poll_interval=0.05)
    server.server_close()
    add("server_socket_closed")
    Path(log_path).write_text(
        "".join(json.dumps(event, separators=(",", ":")) + "\n" for event in events),
        encoding="utf-8",
    )


def read_health(url, timeout=2):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            response.read()
            return response.status, "response"
    except urllib.error.HTTPError as exc:
        exc.read()
        return exc.code, "response"
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as exc:
        return None, f"connection_failed:{exc.__class__.__name__}"


def wait_until_ready(url, process):
    deadline = time.time() + 5
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"server exited during startup with code {process.returncode}")
        status, _ = read_health(url, timeout=1)
        if status == 200:
            return
        time.sleep(0.05)
    raise RuntimeError("server did not become ready within 5 seconds")


def capture_trace(output, port, delay):
    if os.name == "nt":
        raise SystemExit(
            "SIGTERM capture requires Linux/macOS semantics. On Windows run it in Docker; see README.md."
        )

    script = Path(__file__).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        server_log = Path(tmp) / "server-events.jsonl"
        cmd = [
            sys.executable,
            str(script),
            "--server",
            "--port",
            str(port),
            "--delay",
            str(delay),
            "--log",
            str(server_log),
        ]
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        base = f"http://127.0.0.1:{port}"
        client_events = []

        def add(event, **extra):
            client_events.append({"event": event, "epoch": time.time(), **extra})

        try:
            wait_until_ready(f"{base}/health", process)
            origin = time.time()

            def slow_request():
                add("slow_client_start")
                status, detail = read_health(f"{base}/slow", timeout=delay + 5)
                add("slow_client_complete", status=status, detail=detail)

            worker = threading.Thread(target=slow_request)
            worker.start()
            while not any(event["event"] == "slow_client_start" for event in client_events):
                time.sleep(0.005)

            time.sleep(0.25)
            add("sigterm_sent")
            process.send_signal(signal.SIGTERM)
            time.sleep(0.08)
            probe_status, probe_detail = read_health(f"{base}/health", timeout=2)
            add("new_probe_after_sigterm", status=probe_status, detail=probe_detail)
            exit_code = process.wait(timeout=delay + 6)
            add("process_exited", exitCode=exit_code)
            worker.join(timeout=delay + 2)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=2)

        stdout, stderr = process.communicate()
        if stderr.strip():
            raise RuntimeError(f"server wrote stderr: {stderr.strip()}")
        if not server_log.exists():
            raise RuntimeError(f"server did not write its event log; stdout={stdout.strip()!r}")

        server_events = [json.loads(line) for line in server_log.read_text(encoding="utf-8").splitlines()]
        raw_events = server_events + client_events
        raw_events.sort(key=lambda event: event["epoch"])
        timeline = []
        for event in raw_events:
            item = {"event": event["event"], "ms": timestamp_ms(event["epoch"], origin)}
            for key in ("status", "detail", "exitCode"):
                if key in event:
                    item[key] = event[key]
            timeline.append(item)

        lookup = {event["event"]: event for event in timeline}
        required = ["slow_client_start", "sigterm_sent", "new_probe_after_sigterm", "slow_client_complete", "process_exited"]
        missing = [event for event in required if event not in lookup]
        if missing:
            raise RuntimeError(f"trace is missing required events: {missing}")
        if lookup["slow_client_complete"].get("status") != 200:
            raise RuntimeError("in-flight request did not complete with HTTP 200")
        if lookup["process_exited"].get("exitCode") != 0:
            raise RuntimeError("service did not exit cleanly with code 0")
        if lookup["slow_client_complete"]["ms"] <= lookup["sigterm_sent"]["ms"]:
            raise RuntimeError("the request did not cross SIGTERM; increase --delay so the drain path is exercised")
        if lookup["process_exited"]["ms"] < lookup["slow_client_complete"]["ms"]:
            raise RuntimeError("process exited before draining the in-flight request")
        if lookup["process_exited"]["ms"] - lookup["sigterm_sent"]["ms"] < 500:
            raise RuntimeError("drain window is too short to demonstrate graceful shutdown")
        probe = lookup["new_probe_after_sigterm"]
        if probe.get("status") not in (503, None):
            raise RuntimeError(f"unexpected post-SIGTERM probe result: {probe}")
        if probe.get("status") is None and not str(probe.get("detail", "")).startswith("connection_failed"):
            raise RuntimeError(f"unexpected post-SIGTERM probe failure: {probe}")

        summary = {
            "sigtermAfterSlowStartMs": lookup["sigterm_sent"]["ms"],
            "newProbeMs": probe["ms"],
            "newProbeResult": "http_503" if probe.get("status") == 503 else probe.get("detail", "connection_failed"),
            "slowRequestCompletedMs": lookup["slow_client_complete"]["ms"],
            "processExitMs": lookup["process_exited"]["ms"],
            "drainAfterSigtermMs": round(lookup["process_exited"]["ms"] - lookup["sigterm_sent"]["ms"], 3),
        }
        trace = {
            "schemaVersion": 1,
            "measurement": {
                "capturedOn": time.strftime("%Y-%m-%d", time.gmtime()),
                "environment": runtime_environment(),
                "pythonVersion": platform.python_version(),
                "server": "Python ThreadingHTTPServer with non-daemon request threads and SIGTERM-triggered shutdown",
                "signal": "SIGTERM",
                "slowRequestDelayMs": round(delay * 1000, 3),
            },
            "timeline": timeline,
            "summary": summary,
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {output}: drain={summary['drainAfterSigtermMs']}ms probe={summary['newProbeResult']}")
        compare_with_canonical(output.parent, ["graceful-shutdown-trace.json"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, default=18766)
    parser.add_argument("--delay", type=float, default=1.8)
    parser.add_argument("--log", type=Path, default=Path("server-events.jsonl"), help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--write-canonical", action="store_true", help="overwrite the versioned canonical evidence (maintenance operation)")
    args = parser.parse_args()
    from evidence_compare import CANONICAL, compare_with_canonical, resolve_output_dir

    if args.output is not None and args.write_canonical:
        raise SystemExit("--output and --write-canonical are mutually exclusive")
    if args.output is None:
        args.output = resolve_output_dir(args.write_canonical) / "graceful-shutdown-trace.json"
    if args.server:
        run_server(args.port, args.delay, args.log)
    else:
        capture_trace(args.output, args.port, args.delay)


if __name__ == "__main__":
    main()
