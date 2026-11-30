"""Small stdlib HTTP server that exposes deterministic geocoding fixtures."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from geo_engine import geocode_address, reverse_geocode


class LocationHandler(BaseHTTPRequestHandler):
    rate_limited_hits = 0

    def _json(self, status: int, payload: dict, headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        if parsed.path == "/geocode":
            results = geocode_address(query.get("address", [""])[0])
            self._json(200, {"status": "OK" if results else "ZERO_RESULTS", "results": [r.__dict__ for r in results]})
            return
        if parsed.path == "/reverse":
            result = reverse_geocode(float(query["lat"][0]), float(query["lng"][0]))
            self._json(200, {"status": "OK" if result else "ZERO_RESULTS", "results": [result.__dict__] if result else []})
            return
        if parsed.path == "/rate-limited-geocode":
            type(self).rate_limited_hits += 1
            if type(self).rate_limited_hits == 1:
                self._json(429, {"error": "rate limit exceeded"}, {"Retry-After": "2"})
                return
            self._json(200, {"status": "OK", "results": []})
            return
        self._json(404, {"error": "not found"})

    def log_message(self, format: str, *args: object) -> None:
        return


def run(port: int = 8766) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), LocationHandler)
    print(f"mock location server listening on http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    run(args.port)
