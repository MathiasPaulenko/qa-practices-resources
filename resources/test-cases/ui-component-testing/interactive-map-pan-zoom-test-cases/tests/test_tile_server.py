import threading

import requests

from tile_server import make_server


def run_server():
    server = make_server(port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def test_tile_server_returns_png_for_valid_tile_and_404_above_max_zoom():
    server = run_server()
    host, port = server.server_address
    base = f"http://{host}:{port}"

    try:
        valid = requests.get(f"{base}/tiles/3/4/2.png", timeout=5)
        retina = requests.get(f"{base}/tiles/3/4/2@2x.png", timeout=5)
        limited = requests.get(f"{base}/tiles/19/0/0.png", timeout=5)
        invalid = requests.get(f"{base}/tiles/18/0/0.png", timeout=5)
    finally:
        server.shutdown()
        server.server_close()

    assert valid.status_code == 200
    assert valid.headers["Content-Type"] == "image/png"
    assert valid.content.startswith(b"\x89PNG")
    assert retina.status_code == 200
    assert retina.headers["X-Tile-Scale"] == "2"
    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "2"
    assert invalid.status_code == 404
    assert invalid.json()["error"] == "tile not available"
