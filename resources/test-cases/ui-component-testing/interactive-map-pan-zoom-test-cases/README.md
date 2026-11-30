# Interactive Map Pan Zoom Test Cases — Companion

Companion resource for [Interactive Map Pan and Zoom Test Cases](https://qapractices.com/test-cases/interactive-map-pan-zoom-test-cases/).

## Contents

- `map_engine.py` — deterministic Web Mercator camera model with drag pan, focal-point zoom, pinch scale, bounds clamping, keyboard movement, tile-range calculation, generation cancellation, offline recovery and marker screen projection.
- `tile_server.py` — local tile server that returns deterministic PNG tiles through zoom 17, a JSON 404 above that limit, a JSON 429 probe at zoom 19 and retina `@2x` responses.
- `map_fixture.html` — dependency-free browser fixture for manual drag, wheel, pinch, keyboard, resize, fly-to and tile-failure checks. It expects the local tile server on port 8765.
- `tests/test_map_engine.py` — executable versions of the eighteen component cases in the article.
- `tests/test_tile_server.py` — integration check for the local tile server contract.

## Requirements

- Python 3.10+
- pip

## Run the automated checks

```bash
cd resources/test-cases/ui-component-testing/interactive-map-pan-zoom-test-cases
pip install -r requirements.txt
python -m pytest tests/ -q
```

Expected result: `21 passed`.

## Run the manual browser fixture

Terminal 1:

```bash
python tile_server.py --port 8765
```

Then open `map_fixture.html` in a browser. Drag the map, use the mouse wheel, press the zoom buttons, use arrow keys and resize the window. On a touch device, drag with one finger and pinch with two fingers. The fixture is intentionally local: it never calls a production tile provider.

Useful smoke check:

```bash
curl -I http://127.0.0.1:8765/tiles/13/1309/3166.png
curl -i http://127.0.0.1:8765/tiles/18/0/0.png
```

The first response should be `200 OK` with `Content-Type: image/png`; the second should be `404` with a JSON body.

## Case mapping

The pytest module mirrors the article IDs `TC-MAP-001` through `TC-MAP-018`. The three extra checks cover the Web Mercator round trip, deterministic throttling/retina helpers and the tile-server contract. The model is not a replacement for a real browser test: use it to make assertions deterministic, then automate the riskiest gestures with Playwright 1.65.1 or a device cloud when the map ships in a real application.
