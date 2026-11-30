"""Deterministic geolocation and geocoding model used by the companion tests."""

from __future__ import annotations

from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt
from typing import Iterable

EARTH_RADIUS_M = 6_371_000


@dataclass(frozen=True)
class GeoPosition:
    lat: float
    lng: float
    accuracy_m: float
    timestamp_s: float
    source: str = "gps"


@dataclass(frozen=True)
class GeocodeResult:
    address: str
    lat: float
    lng: float
    partial_match: bool = False
    confidence: str = "high"


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lng: float


@dataclass(frozen=True)
class Route:
    mode: str
    distance_m: float
    duration_s: int
    status: str
    notice: str = ""


PRECISE_FIX = GeoPosition(37.7749, -122.4194, 8.0, 1_700_000_000.0)
APPROXIMATE_FIX = GeoPosition(37.7756, -122.4191, 900.0, 1_700_000_000.0, "network")


GEOCODE_FIXTURES = {
    "one ferry building, san francisco, ca": [
        GeocodeResult("One Ferry Building, San Francisco, CA 94111, USA", 37.7955, -122.3933)
    ],
    "123 main st": [
        GeocodeResult("123 Main St, San Francisco, CA, USA", 37.7749, -122.4194, True, "medium"),
        GeocodeResult("123 Main St, Oakland, CA, USA", 37.8044, -122.2711, True, "medium"),
    ],
    "ferry building": [
        GeocodeResult("Ferry Building, San Francisco, CA, USA", 37.7955, -122.3933, True, "medium")
    ],
}

REVERSE_FIXTURES = {
    (40.7128, -74.0060): GeocodeResult("New York, NY 10007, USA", 40.7128, -74.0060, False, "high"),
    (37.7955, -122.3933): GeocodeResult("One Ferry Building, San Francisco, CA 94111, USA", 37.7955, -122.3933, False, "high"),
}


def validate_coordinates(lat: float, lng: float) -> tuple[float, float]:
    """Validate a WGS84 coordinate pair without silently correcting it."""
    if not -90 <= lat <= 90:
        raise ValueError("latitude outside [-90, 90]")
    if not -180 <= lng <= 180:
        raise ValueError("longitude outside [-180, 180]")
    return lat, lng


def detect_swapped_coordinates(lat: float, lng: float) -> bool:
    """Return True when the values are plausible only if latitude and longitude were swapped."""
    return not -90 <= lat <= 90 and -90 <= lng <= 90 and -180 <= lat <= 180


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calculate the great-circle distance in meters."""
    validate_coordinates(lat1, lng1)
    validate_coordinates(lat2, lng2)
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))


def shortest_longitude_delta(from_lng: float, to_lng: float) -> float:
    """Calculate the signed shortest longitude delta in degrees."""
    return (to_lng - from_lng + 180) % 360 - 180


def accuracy_decision(position: GeoPosition, precise_limit_m: float = 50.0, usable_limit_m: float = 500.0) -> str:
    """Classify a fix as precise, approximate, or unusable for pin placement."""
    if position.accuracy_m <= precise_limit_m:
        return "precise"
    if position.accuracy_m <= usable_limit_m:
        return "approximate"
    return "unusable"


def permission_transition(state: str, event: str) -> str:
    """Small permission state machine for prompt, denial, revocation and manual fallback."""
    transitions = {
        ("prompt", "grant"): "granted",
        ("prompt", "deny"): "denied",
        ("granted", "revoke"): "denied",
        ("granted", "approximate"): "approximate",
        ("approximate", "upgrade"): "granted",
        ("denied", "manual_entry"): "manual",
        ("manual", "grant"): "granted",
    }
    return transitions.get((state, event), state)


def location_error_kind(exc_timeout: bool = False, position_unavailable: bool = False) -> str:
    if exc_timeout:
        return "timeout"
    if position_unavailable:
        return "position_unavailable"
    return "unknown"


def geocode_address(address: str) -> list[GeocodeResult]:
    """Return deterministic geocoding candidates for a normalized address string."""
    normalized = " ".join(address.strip().lower().split())
    return list(GEOCODE_FIXTURES.get(normalized, []))


def reverse_geocode(lat: float, lng: float) -> GeocodeResult | None:
    """Reverse geocode known coordinates from the deterministic fixture."""
    validate_coordinates(lat, lng)
    return REVERSE_FIXTURES.get((round(lat, 4), round(lng, 4)))


def sort_places_by_distance(origin: GeoPosition, places: Iterable[Place]) -> list[tuple[Place, float]]:
    """Sort places by haversine distance from the user's position."""
    ranked = [(place, haversine_m(origin.lat, origin.lng, place.lat, place.lng)) for place in places]
    return sorted(ranked, key=lambda item: item[1])


def plan_route(origin: GeoPosition, destination: Place, mode: str, road_closed: bool = False) -> Route:
    """Return a deterministic route result, including a closure fallback."""
    distance = haversine_m(origin.lat, origin.lng, destination.lat, destination.lng)
    speed_mps = {"walking": 1.4, "driving": 11.0, "cycling": 4.5}.get(mode)
    if speed_mps is None:
        raise ValueError("unsupported travel mode")
    if road_closed:
        return Route(mode, distance * 1.25, int(distance * 1.25 / speed_mps), "rerouted", "road closure avoided")
    return Route(mode, distance, int(distance / speed_mps), "ok")


def retry_delay_s(retry_after_header: str | None, attempt: int, cap_s: float = 30.0) -> float:
    """Honor Retry-After when present; otherwise use capped exponential backoff."""
    if retry_after_header is not None:
        return min(float(retry_after_header), cap_s)
    return min(2 ** attempt, cap_s)


def plausible_movement(previous: GeoPosition, current: GeoPosition, max_speed_mps: float = 35.0) -> bool:
    """Reject impossible GPS jumps using elapsed time and a conservative speed budget."""
    elapsed = max(current.timestamp_s - previous.timestamp_s, 0.001)
    distance = haversine_m(previous.lat, previous.lng, current.lat, current.lng)
    allowed = max_speed_mps * elapsed + previous.accuracy_m + current.accuracy_m
    return distance <= allowed


class WatchSession:
    """Minimal watchPosition-like session used to test revocation behavior."""

    def __init__(self) -> None:
        self.active = True
        self.updates: list[GeoPosition] = []
        self.permission = "granted"

    def push(self, position: GeoPosition) -> bool:
        if not self.active or self.permission != "granted":
            return False
        self.updates.append(position)
        return True

    def revoke(self) -> None:
        self.permission = permission_transition(self.permission, "revoke")
        self.active = False


class TileCache:
    """Deterministic offline tile cache with a visible-only recovery queue."""

    def __init__(self, cached: set[str], visible: set[str]) -> None:
        self.cached = set(cached)
        self.visible = set(visible)
        self.offline = False
        self.pending: list[str] = []

    def renderable_now(self) -> set[str]:
        return self.visible & self.cached

    def go_offline(self) -> None:
        self.offline = True

    def pan_to(self, visible: set[str]) -> None:
        self.visible = set(visible)
        if self.offline:
            for tile in sorted(self.visible - self.cached):
                if tile not in self.pending:
                    self.pending.append(tile)

    def reconnect(self) -> list[str]:
        self.offline = False
        recovery = [tile for tile in self.pending if tile in self.visible]
        self.pending.clear()
        self.cached.update(recovery)
        return recovery
