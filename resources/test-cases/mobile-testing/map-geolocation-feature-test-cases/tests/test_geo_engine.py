import pytest

from geo_engine import (
    APPROXIMATE_FIX,
    PRECISE_FIX,
    GeoPosition,
    Place,
    TileCache,
    WatchSession,
    accuracy_decision,
    detect_swapped_coordinates,
    geocode_address,
    haversine_m,
    location_error_kind,
    permission_transition,
    plan_route,
    plausible_movement,
    retry_delay_s,
    reverse_geocode,
    shortest_longitude_delta,
    sort_places_by_distance,
    validate_coordinates,
)


def test_tc_geo_001_permission_grant_enables_precise_centering():
    state = permission_transition("prompt", "grant")
    assert state == "granted"
    assert accuracy_decision(PRECISE_FIX) == "precise"


def test_tc_geo_002_accuracy_radius_controls_pin_confidence():
    assert accuracy_decision(GeoPosition(37.7749, -122.4194, 20.0, 0.0)) == "precise"
    assert accuracy_decision(GeoPosition(37.7749, -122.4194, 120.0, 0.0)) == "approximate"
    assert accuracy_decision(GeoPosition(37.7749, -122.4194, 900.0, 0.0)) == "unusable"


def test_tc_geo_003_exact_address_geocodes_to_known_coordinates():
    results = geocode_address("One Ferry Building, San Francisco, CA")
    assert len(results) == 1
    assert results[0].lat == pytest.approx(37.7955)
    assert results[0].lng == pytest.approx(-122.3933)
    assert results[0].partial_match is False


def test_tc_geo_004_reverse_geocode_returns_address_for_known_coordinates():
    result = reverse_geocode(40.7128, -74.0060)
    assert result is not None
    assert "New York" in result.address
    assert result.confidence == "high"


def test_tc_geo_005_nearby_places_are_sorted_by_haversine_distance():
    places = [
        Place("Far cafe", 37.8044, -122.2711),
        Place("Ferry Building", 37.7955, -122.3933),
        Place("Corner store", 37.7750, -122.4193),
    ]
    ranked = sort_places_by_distance(PRECISE_FIX, places)
    assert [place.name for place, _ in ranked] == ["Corner store", "Ferry Building", "Far cafe"]
    assert ranked[0][1] < ranked[1][1] < ranked[2][1]


def test_tc_geo_006_road_closure_reroutes_with_longer_path():
    destination = Place("Pickup point", 37.7955, -122.3933)
    normal = plan_route(PRECISE_FIX, destination, "walking")
    rerouted = plan_route(PRECISE_FIX, destination, "walking", road_closed=True)
    assert normal.status == "ok"
    assert rerouted.status == "rerouted"
    assert rerouted.distance_m > normal.distance_m
    assert "closure" in rerouted.notice


def test_tc_geo_007_permission_denied_uses_manual_fallback():
    state = permission_transition("prompt", "deny")
    assert state == "denied"
    assert permission_transition(state, "manual_entry") == "manual"


def test_tc_geo_008_revoked_permission_stops_watch_updates():
    session = WatchSession()
    assert session.push(PRECISE_FIX) is True
    session.revoke()
    assert session.push(PRECISE_FIX) is False
    assert len(session.updates) == 1


def test_tc_geo_009_timeout_and_unavailable_errors_are_distinct():
    assert location_error_kind(exc_timeout=True) == "timeout"
    assert location_error_kind(position_unavailable=True) == "position_unavailable"


def test_tc_geo_010_ambiguous_address_returns_multiple_candidates():
    results = geocode_address("123 Main St")
    assert len(results) == 2
    assert all(result.partial_match for result in results)
    assert {result.address for result in results} != {"123 Main St"}


def test_tc_geo_011_unknown_address_returns_zero_results():
    assert geocode_address("definitely not a real address 987654") == []


def test_tc_geo_012_invalid_or_swapped_coordinates_are_rejected():
    with pytest.raises(ValueError):
        validate_coordinates(122.4194, -37.7749)
    assert detect_swapped_coordinates(122.4194, -37.7749) is True


def test_tc_geo_013_rate_limit_honors_retry_after_before_backoff():
    assert retry_delay_s("2", attempt=3) == 2.0
    assert retry_delay_s(None, attempt=3) == 8
    assert retry_delay_s(None, attempt=20, cap_s=30.0) == 30.0


def test_tc_geo_014_offline_cache_recovers_only_visible_tiles():
    cache = TileCache({"13/1/1"}, {"13/1/1"})
    cache.go_offline()
    cache.pan_to({"13/1/1", "13/1/2", "13/2/1"})
    assert cache.renderable_now() == {"13/1/1"}
    assert cache.reconnect() == ["13/1/2", "13/2/1"]
    cache.pan_to({"13/9/9"})
    assert cache.reconnect() == []


def test_tc_geo_015_impossible_gps_jump_is_rejected():
    previous = GeoPosition(37.7749, -122.4194, 10.0, 100.0)
    current = GeoPosition(40.7128, -74.0060, 10.0, 105.0)
    assert plausible_movement(previous, current) is False


def test_tc_geo_016_low_accuracy_network_fix_is_not_precise():
    assert accuracy_decision(APPROXIMATE_FIX) == "unusable"
    assert APPROXIMATE_FIX.source == "network"


def test_tc_geo_017_antimeridian_uses_shortest_longitude_path():
    assert shortest_longitude_delta(179.0, -179.0) == 2.0
    near = haversine_m(0.0, 179.9, 0.0, -179.9)
    far = haversine_m(0.0, 179.9, 0.0, 0.0)
    assert near < far


def test_tc_geo_018_approximate_permission_uses_coarse_mode():
    state = permission_transition("granted", "approximate")
    assert state == "approximate"
    assert accuracy_decision(APPROXIMATE_FIX) == "unusable"
    assert permission_transition(state, "upgrade") == "granted"
