"""Local deterministic tile server for manual checks and integration tests."""

from __future__ import annotations

import argparse
import base64
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)
TILE_RE = re.compile(r"^/tiles/(\d+)/(\d+)/(\d+)(@2x)?\.png$")


class TileRequestHandler(BaseHTTPRequestHandler):
    server_version = "QAPMapTileServer/1.0"

    def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
        match = TILE_RE.match(self.path)
        if not match:
            self._json(404, {"error": "unknown route"})
            return

        z, x, y = (int(part) for part in match.groups()[:3])
        retina = match.group(4) == "@2x"
        max_tile = (2**z) - 1 if z < 31 else -1
        if z == 19:
            self._json(429, {"error": "tile rate limited", "z": z, "x": x, "y": y}, {"Retry-After": "2"})
            return
        if z > 17 or x < 0 or y < 0 or x > max_tile or y > max_tile:
            self._json(404, {"error": "tile not available", "z": z, "x": x, "y": y})
            return

        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Cache-Control", "public, max-age=60")
        if retina:
            self.send_header("X-Tile-Scale", "2")
        self.send_header("Content-Length", str(len(PNG_1X1)))
        self.end_headers()
        self.wfile.write(PNG_1X1)

    def log_message(self, format: str, *args: object) -> None:
        return

    def _json(self, status: int, payload: dict[str, object], headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def make_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), TileRequestHandler)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = make_server(args.host, args.port)
    print(f"Serving tiles at http://{args.host}:{args.port}/tiles/{{z}}/{{x}}/{{y}}.png")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
