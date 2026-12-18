"""Post-deploy smoke test: health endpoint reachable and serving the version you just deployed.

The checks mirror the Cutover Smoke Tests area of the checklist: the health
endpoint answers 200 and reports the exact deployed version — not just any 2xx.

Usage:
    python post-deploy-smoke-test.py https://app.example.com 2.4.1 [--environment production]

Exit code is 0 when every check passes, 1 otherwise. No dependencies beyond
the Python 3.10+ standard library — it runs in minimal deploy containers.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request


def main() -> int:
    parser = argparse.ArgumentParser(description="Post-deploy smoke test")
    parser.add_argument("base_url", help="Base URL of the deployed service, e.g. https://app.example.com")
    parser.add_argument("expected_version", help="Version string the deploy must report, e.g. 2.4.1")
    parser.add_argument("--environment", default=None, help="If given, the health payload must report this environment")
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()

    url = args.base_url.rstrip("/") + "/health"
    failures = []

    try:
        with urllib.request.urlopen(url, timeout=args.timeout) as response:
            status = response.status
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"FAIL: {url} answered HTTP {exc.code}")
        return 1
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"FAIL: {url} unreachable: {exc}")
        return 1
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"FAIL: {url} did not return valid JSON: {exc}")
        return 1

    if status != 200:
        failures.append(f"health endpoint answered {status}, expected 200")

    version = payload.get("version")
    if version != args.expected_version:
        failures.append(f"reported version {version!r}, expected {args.expected_version!r} — the old artifact may still be serving")

    if args.environment is not None:
        environment = payload.get("environment")
        if environment != args.environment:
            failures.append(f"reported environment {environment!r}, expected {args.environment!r} — you may be smoke-testing the wrong target")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print(f"PASS: {url} healthy, version {version}, environment {payload.get('environment')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
