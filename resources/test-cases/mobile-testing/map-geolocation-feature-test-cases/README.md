# Map and Geolocation Test Cases Companion

Deterministic companion for the QA Practices article [Map and Geolocation Test Cases](https://qapractices.com/test-cases/map-geolocation-feature-test-cases/).

The suite models a CityBites-like store finder without calling Google, Mapbox, a device GPS radio, or any paid API. It covers permission transitions, accuracy classification, geocoding, reverse geocoding, distance ranking, route fallback, rate limits, offline tile recovery, GPS jumps, swapped coordinates, and antimeridian distance.

## Requirements

- Python 3.10 or newer
- pip
- pytest 9.2.0 (pinned in `requirements.txt`)

No browser, API key, GPS hardware, or network access is required for the unit tests. The optional mock server uses only the Python standard library.

## Setup

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Run the tests

```bash
python -m pytest tests/ -q
```

Expected output:

```text
..................                                                       [100%]
18 passed
```

## Optional mock server

Start the deterministic HTTP fixture:

```bash
python mock_location_server.py --port 8766
```

Then query it:

```bash
curl "http://127.0.0.1:8766/geocode?address=One%20Ferry%20Building%2C%20San%20Francisco%2C%20CA"
curl "http://127.0.0.1:8766/reverse?lat=40.7128&lng=-74.0060"
curl -i "http://127.0.0.1:8766/rate-limited-geocode"
```

The first request to `/rate-limited-geocode` returns HTTP 429 with `Retry-After: 2`; the next request returns HTTP 200. Restart the server to reset that counter.

## Article case mapping

| Article case | Executable test |
|---|---|
| TC-GEO-001 Permission grant centers the map | `test_tc_geo_001_permission_grant_enables_precise_centering` |
| TC-GEO-002 Accuracy radius controls pin confidence | `test_tc_geo_002_accuracy_radius_controls_pin_confidence` |
| TC-GEO-003 Exact address geocoding | `test_tc_geo_003_exact_address_geocodes_to_known_coordinates` |
| TC-GEO-004 Reverse geocoding | `test_tc_geo_004_reverse_geocode_returns_address_for_known_coordinates` |
| TC-GEO-005 Nearby places sorted by distance | `test_tc_geo_005_nearby_places_are_sorted_by_haversine_distance` |
| TC-GEO-006 Road closure route fallback | `test_tc_geo_006_road_closure_reroutes_with_longer_path` |
| TC-GEO-007 Permission denial manual fallback | `test_tc_geo_007_permission_denied_uses_manual_fallback` |
| TC-GEO-008 Revoked permission stops watch | `test_tc_geo_008_revoked_permission_stops_watch_updates` |
| TC-GEO-009 Timeout versus unavailable | `test_tc_geo_009_timeout_and_unavailable_errors_are_distinct` |
| TC-GEO-010 Ambiguous address candidates | `test_tc_geo_010_ambiguous_address_returns_multiple_candidates` |
| TC-GEO-011 Zero-result address | `test_tc_geo_011_unknown_address_returns_zero_results` |
| TC-GEO-012 Invalid or swapped coordinates | `test_tc_geo_012_invalid_or_swapped_coordinates_are_rejected` |
| TC-GEO-013 Rate limit and Retry-After | `test_tc_geo_013_rate_limit_honors_retry_after_before_backoff` |
| TC-GEO-014 Offline tile recovery | `test_tc_geo_014_offline_cache_recovers_only_visible_tiles` |
| TC-GEO-015 Impossible GPS jump | `test_tc_geo_015_impossible_gps_jump_is_rejected` |
| TC-GEO-016 Low-accuracy network fix | `test_tc_geo_016_low_accuracy_network_fix_is_not_precise` |
| TC-GEO-017 Antimeridian distance | `test_tc_geo_017_antimeridian_uses_shortest_longitude_path` |
| TC-GEO-018 Approximate permission mode | `test_tc_geo_018_approximate_permission_uses_coarse_mode` |

## What is intentionally not covered

The companion does not validate pan/zoom gestures, Web Mercator tile math, geofence entry or exit events, or a production geocoding provider. Those require their own fixtures and provider contracts. The article links to the pan/zoom companion for gesture and tile-loading coverage.
