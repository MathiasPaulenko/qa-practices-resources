#!/usr/bin/env python3
# Requires: Python 3.12, requests 2.32
"""Test an endpoint for reflected XSS by verifying contextual HTML escaping."""
import argparse
import html
import sys
import requests

CANARY_PAYLOAD = "<script>console.log('XSS_PROBE')</script>"


def probe_endpoint(url: str, param_name: str = "q") -> str:
    """Evaluate whether an input parameter is reflected unencoded."""
    response = requests.get(url, params={param_name: CANARY_PAYLOAD}, timeout=10)
    
    if CANARY_PAYLOAD in response.text:
        return "REFLECTED_UNENCODED: Vulnerability detected, payload rendered verbatim"
    elif html.escape(CANARY_PAYLOAD) in response.text:
        return "REFLECTED_ENCODED: Passed, payload is HTML-escaped in response"
    return "NOT_REFLECTED: Input parameter is omitted from response body"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reflected XSS Probe")
    parser.add_argument("--url", required=True, help="Target URL (e.g. https://staging.qa.local/search)")
    parser.add_argument("--param", default="q", help="Query parameter name to test")
    args = parser.parse_args()

    result = probe_endpoint(args.url, args.param)
    print(f"[{args.url}] Result: {result}")
    
    if result.startswith("REFLECTED_UNENCODED"):
        sys.exit(1)
