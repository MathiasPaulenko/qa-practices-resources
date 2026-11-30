import math

import pytest

from map_engine import (
    MapCamera,
    TileCoord,
    TileLoader,
    lat_lng_to_world,
    pinch_zoom,
    rate_limit_retry_delay,
    scaled_tile_path,
    shortest_lng_delta,
    touch_action,
    world_to_lat_lng,
)


def make_camera(**overrides):
    values = {
        "center_lat": 37.7749,
        "center_lng": -122.4194,
        "zoom": 13.0,
        "viewport_width": 800,
        "viewport_height": 600,
    }
    values.update(overrides)
    return MapCamera(**values)


def focal_lat_lng(camera, focal_x, focal_y):
    center_x, center_y = camera.center_world()
    return world_to_lat_lng(
        center_x + focal_x - camera.viewport_width / 2.0,
        center_y + focal_y - camera.viewport_height / 2.0,
        camera.zoom,
    )


def test_tc_map_001_drag_pan_updates_center_and_tile_coverage():
    camera = make_camera()
    before_lng = camera.center_lng
    before_tiles = set(camera.visible_tiles())

    camera.pan_pixels(600, 0)

    assert camera.center_lng < before_lng
    assert set(camera.visible_tiles()) != before_tiles
    assert "moveend" in camera.events


def test_tc_map_002_wheel_zoom_keeps_cursor_focal_point():
    camera = make_camera()
    focal = (620, 180)
    lat, lng = focal_lat_lng(camera, *focal)

    applied = camera.zoom_at(focal[0], focal[1], 1.0)
    screen_x, screen_y = camera.screen_position(lat, lng)

    assert applied == pytest.approx(1.0)
    assert screen_x == pytest.approx(focal[0], abs=0.75)
    assert screen_y == pytest.approx(focal[1], abs=0.75)


def test_tc_map_003_pinch_zoom_uses_midpoint_and_scale():
    camera = make_camera()
    start_a = (350, 300)
    start_b = (450, 300)
    end_a = (300, 300)
    end_b = (500, 300)

    assert pinch_zoom(camera, start_a, start_b, end_a, end_b) is True
    assert camera.zoom == pytest.approx(14.0)
    assert camera.center_lat == pytest.approx(37.7749, abs=0.0001)
    assert camera.center_lng == pytest.approx(-122.4194, abs=0.0001)


def test_tc_map_004_zoom_controls_clamp_min_and_max():
    camera = make_camera(zoom=4.0, min_zoom=2.0, max_zoom=4.0)

    assert camera.zoom_in() == 0.0
    assert camera.zoom == 4.0
    assert "zoomclamp" in camera.events

    camera.zoom = 2.0
    assert camera.zoom_out() == 0.0
    assert camera.zoom == 2.0


def test_tc_map_005_fly_to_lands_within_coordinate_tolerance():
    camera = make_camera()

    camera.fly_to(48.8566, 2.3522, 12.0)

    assert camera.center_lat == pytest.approx(48.8566, abs=1e-9)
    assert camera.center_lng == pytest.approx(2.3522, abs=1e-9)
    assert camera.zoom == 12.0
    assert "flyend" in camera.events


def test_tc_map_006_pan_clamps_at_world_bounds_without_invalid_tiles():
    camera = make_camera(center_lat=0.0, center_lng=179.9, zoom=2.0, wrap=False)

    camera.pan_pixels(-5000, 0)

    assert -180.0 <= camera.center_lng <= 180.0
    max_tile = (2 ** int(camera.zoom)) - 1
    assert all(0 <= tile.x <= max_tile for tile in camera.visible_tiles())


def test_tc_map_007_rapid_zoom_discards_stale_tile_generation():
    camera = make_camera()
    loader = TileLoader()
    generation_one, tiles_one = loader.request_visible(camera)

    camera.zoom_in()
    generation_two, _ = loader.request_visible(camera)
    result = loader.complete(generation_one, tiles_one[0], 200, b"old")

    assert generation_two == generation_one + 1
    assert result == "stale-discarded"
    assert tiles_one[0] not in loader.cache


def test_tc_map_008_tile_404_retries_once_then_uses_fallback():
    camera = make_camera()
    loader = TileLoader(max_retries=1)
    generation, tiles = loader.request_visible(camera)
    tile = tiles[0]

    assert loader.complete(generation, tile, 404) == "retry-queued"
    assert loader.complete(generation, tile, 404) == "fallback"
    assert loader.state_for(tile) == "fallback"
    assert loader.retry_counts[tile] == 1


def test_tc_map_009_offline_pan_preserves_cache_and_recovers_visible_tiles():
    camera = make_camera()
    loader = TileLoader()
    generation, tiles = loader.request_visible(camera)
    cached_tile = tiles[0]
    loader.complete(generation, cached_tile, 200, b"cached")

    camera.pan_pixels(600, 0)
    loader.go_offline()
    _, offline_tiles = loader.request_visible(camera)

    assert cached_tile in offline_tiles or cached_tile in loader.cache
    assert loader.offline_queue
    recovered = loader.reconnect(camera)
    assert recovered
    assert all(tile in camera.visible_tiles() for tile in recovered)


def test_tc_map_010_hidden_container_invalidates_size_when_shown():
    camera = make_camera(viewport_width=1, viewport_height=1)
    hidden_tile_count = len(camera.visible_tiles())

    camera.resize(800, 600)

    assert "invalidate_size" in camera.events
    assert len(camera.visible_tiles()) > hidden_tile_count


def test_tc_map_011_resize_preserves_center_and_expands_tile_coverage():
    camera = make_camera()
    before_lat = camera.center_lat
    before_lng = camera.center_lng
    before_width = len({tile.x for tile in camera.visible_tiles()})

    camera.resize(1200, 500)

    assert camera.center_lat == pytest.approx(before_lat)
    assert camera.center_lng == pytest.approx(before_lng)
    assert len({tile.x for tile in camera.visible_tiles()}) >= before_width


def test_tc_map_012_touch_conflict_has_one_explicit_owner():
    assert touch_action(1, capture_single_pointer=True) == "map-pan"
    assert touch_action(1, capture_single_pointer=False) == "page-scroll"
    assert touch_action(2) == "map-pinch"


def test_tc_map_013_coincident_pinch_contacts_are_ignored():
    camera = make_camera()
    before_zoom = camera.zoom

    handled = pinch_zoom(camera, (400, 300), (405, 300), (401, 300), (404, 300))

    assert handled is False
    assert camera.zoom == before_zoom
    assert "pinchignored" in camera.events


def test_tc_map_014_resize_during_pinch_keeps_focal_point_stable():
    camera = make_camera()
    camera.resize(390, 700)
    focal = (195, 350)
    lat, lng = focal_lat_lng(camera, *focal)

    pinch_zoom(camera, (150, 350), (240, 350), (110, 350), (280, 350))
    screen_x, screen_y = camera.screen_position(lat, lng)

    assert screen_x == pytest.approx(focal[0], abs=0.75)
    assert screen_y == pytest.approx(focal[1], abs=0.75)


def test_tc_map_015_zoom_zero_does_not_duplicate_or_drop_tiles():
    camera = make_camera(center_lat=0.0, center_lng=0.0, zoom=0.0, min_zoom=0.0, wrap=True)

    tiles = camera.visible_tiles()

    assert tiles
    assert len(tiles) == len(set(tiles))
    assert all(tile.z == 0 and tile.x == 0 and tile.y == 0 for tile in tiles)


def test_tc_map_016_antimeridian_uses_shortest_longitude_path():
    assert shortest_lng_delta(179.0, -179.0) == pytest.approx(2.0)
    assert abs(shortest_lng_delta(179.0, -179.0)) < 180.0

    camera = make_camera(center_lat=0.0, center_lng=179.9, zoom=2.0, wrap=True)
    xs = {tile.x for tile in camera.visible_tiles()}
    assert xs
    assert all(0 <= x <= 3 for x in xs)


def test_tc_map_017_keyboard_pan_zoom_and_unknown_keys_are_deterministic():
    camera = make_camera()
    before_lng = camera.center_lng

    assert camera.keyboard("ArrowRight") == "pan"
    assert camera.center_lng != before_lng
    assert camera.keyboard("+") == "zoom"
    assert camera.keyboard("Escape") == "ignored"


def test_tc_map_018_marker_projection_tracks_pan_without_pixel_drift():
    camera = make_camera()
    marker_lat, marker_lng = 37.7899, -122.4044
    before_x, before_y = camera.screen_position(marker_lat, marker_lng)

    camera.pan_pixels(100, 0)
    after_x, after_y = camera.screen_position(marker_lat, marker_lng)

    assert after_x - before_x == pytest.approx(100.0, abs=0.75)
    assert after_y - before_y == pytest.approx(0.0, abs=0.75)


def test_rate_limit_and_retina_tile_contracts_are_deterministic():
    tile = TileCoord(13, 1309, 3166)

    assert rate_limit_retry_delay("2", attempt=1) == pytest.approx(2.0)
    assert rate_limit_retry_delay(None, attempt=1) == pytest.approx(2.0)
    assert rate_limit_retry_delay(None, attempt=6) == pytest.approx(30.0)
    assert scaled_tile_path(tile, 1.0) == "/tiles/13/1309/3166.png"
    assert scaled_tile_path(tile, 2.0) == "/tiles/13/1309/3166@2x.png"


def test_web_mercator_round_trip_stays_within_tolerance():
    lat, lng = 37.7749, -122.4194
    x, y = lat_lng_to_world(lat, lng, 13)
    round_lat, round_lng = world_to_lat_lng(x, y, 13)

    assert round_lat == pytest.approx(lat, abs=1e-8)
    assert round_lng == pytest.approx(lng, abs=1e-8)
    assert math.isfinite(x) and math.isfinite(y)
