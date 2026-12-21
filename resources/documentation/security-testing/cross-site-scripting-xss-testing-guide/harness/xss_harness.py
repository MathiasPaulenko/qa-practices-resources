#!/usr/bin/env python3
# Requires: Python 3.12 (stdlib only)
"""Deliberately vulnerable/defended XSS test harness for the companion probes.

Serves reflection endpoints in both escaped and verbatim variants, CSP
endpoints with strict, loose and absent policies, and an attribute-injection
lab used by the browser evidence capture. Everything is local-only: bind to
127.0.0.1 and point the probes at it instead of a real staging app.

    python harness/xss_harness.py --port 8123
"""
import argparse
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PAGE_HEAD = (
    "<!DOCTYPE html><html><head><meta charset='utf-8'>"
    "<title>xss-harness</title></head><body>"
)
PAGE_TAIL = "</body></html>"


def search_page(query: str | None, encode: bool) -> str:
    """Render the search page with the query reflected escaped or verbatim."""
    reflected = "" if query is None else (html.escape(query) if encode else query)
    return (
        PAGE_HEAD
        + "<h1>Search</h1>"
        + f"<div id=\"result\">{reflected}</div>"
        + PAGE_TAIL
    )


def attribute_lab_page(query: str, encode: bool) -> str:
    """Reflect the query inside an <input value> attribute, raw or encoded.

    The page labels its own mode so browser-captured frames are
    self-explanatory without post-production editing.
    """
    reflected = html.escape(query, quote=True) if encode else query
    mode_label = "encoded" if encode else "raw"
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<title>attribute-lab</title>"
        "<style>"
        "body{font-family:system-ui,sans-serif;margin:0;background:#f8fafc;color:#0f172a}"
        ".banner{background:#0f172a;color:#e2e8f0;padding:18px 28px}"
        ".banner h1{margin:0;font-size:22px}"
        ".banner code{color:#7dd3fc;font-size:15px}"
        ".sink{margin:28px;padding:20px;border:2px dashed #94a3b8;border-radius:8px;background:#fff}"
        ".sink p{margin:0 0 12px;font-size:15px}"
        "input{width:100%;padding:12px;font-family:Consolas,monospace;font-size:16px;box-sizing:border-box}"
        "</style></head><body>"
        "<div class=\"banner\"><h1>attribute-lab &mdash; reflection sink: "
        f"<code>&lt;input value=\"USER_INPUT\"&gt;</code> &mdash; mode: <code>{mode_label}</code></h1></div>"
        "<div class=\"sink\"><p>Server-side reflection of the <code>q</code> parameter:</p>"
        f"<input type=\"text\" value=\"{reflected}\">"
        "</div>"
        "</body></html>"
    )


class HarnessHandler(BaseHTTPRequestHandler):
    """Route requests to the vulnerable or defended variant of each endpoint."""

    server_version = "XSSHarness/1.0"

    def _send_html(self, body: str, extra_headers: dict[str, str] | None = None) -> None:
        payload = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        query = params.get("q", [None])[0]
        route = parsed.path.rstrip("/")

        if route == "/search-encoded":
            self._send_html(search_page(query, encode=True))
        elif route == "/search-raw":
            self._send_html(search_page(query, encode=False))
        elif route == "/no-reflect":
            self._send_html(PAGE_HEAD + "<h1>Search</h1><div id=\"result\"></div>" + PAGE_TAIL)
        elif route == "/loose-csp":
            self._send_html(
                PAGE_HEAD + "<h1>loose-csp</h1>" + PAGE_TAIL,
                {"Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'"},
            )
        elif route == "/strict-csp":
            self._send_html(
                PAGE_HEAD + "<h1>strict-csp</h1>" + PAGE_TAIL,
                {"Content-Security-Policy": "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'self'"},
            )
        elif route == "/no-csp":
            self._send_html(PAGE_HEAD + "<h1>no-csp</h1>" + PAGE_TAIL)
        elif route == "/attribute-lab":
            mode = params.get("mode", ["raw"])[0]
            self._send_html(attribute_lab_page(query or "", encode=(mode == "encoded")))
        else:
            self.send_error(404, "unknown harness route")

    def log_message(self, format: str, *args) -> None:
        """Stay silent so probe stdout timestamps reflect only probe behavior."""


def main() -> None:
    parser = argparse.ArgumentParser(description="XSS test harness")
    parser.add_argument("--port", type=int, default=8123)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), HarnessHandler)
    print(f"xss-harness listening on http://127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
