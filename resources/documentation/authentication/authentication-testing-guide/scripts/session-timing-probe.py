"""Measure login response times for valid vs. invalid usernames.

A measurable difference means the endpoint leaks account existence
(timing attack / user enumeration oracle).

Requires: Python 3.10+, requests 2.32.3
Usage:    python session-timing-probe.py https://staging.example.com/api/login
"""
import statistics
import sys
import time

import requests

SAMPLES = 12


def probe(url: str, email: str, password: str) -> list[float]:
    times = []
    for _ in range(SAMPLES):
        start = time.perf_counter()
        requests.post(url, json={"email": email, "password": password}, timeout=10)
        times.append((time.perf_counter() - start) * 1000)
        time.sleep(0.5)  # be polite to the staging server
    return times


def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else "https://staging.example.com/api/login"
    valid = probe(url, "qa.valid.user@testcorp.dev", "definitely-wrong")
    unknown = probe(url, "nobody-here@testcorp.dev", "definitely-wrong")

    v_med, u_med = statistics.median(valid), statistics.median(unknown)
    print(f"valid user, wrong password: median {v_med:.1f} ms")
    print(f"unknown user:               median {u_med:.1f} ms")
    print(f"difference: {abs(v_med - u_med):.1f} ms")

    if abs(v_med - u_med) > 50:
        print("WARNING: timing differs by >50ms — the endpoint likely leaks account existence.")
        sys.exit(1)
    print("OK: response times are indistinguishable.")


if __name__ == "__main__":
    main()
