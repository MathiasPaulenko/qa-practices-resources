"""Deterministic map camera, tile and gesture model used by the companion tests."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

TILE_SIZE = 256
MAX_MERCATOR_LAT = 85.05112878


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def normalize_lng(lng: float) -> float:
    return ((lng + 180.0) % 360.0) - 180.0


def shortest_lng_delta(start: float, end: float) -> float:
    """Return the shortest signed longitude delta from start to end."""
    return ((end - start + 540.0) % 360.0) - 180.0


def lat_lng_to_world(lat: float, lng: float, zoom: float) -> tuple[float, float]:
    """Project Web Mercator coordinates into world pixels at a zoom level."""
    if not -MAX_MERCATOR_LAT <= lat <= MAX_MERCATOR_LAT:
        raise ValueError(f"latitude outside Web Mercator range: {lat}")
    if not -180.0 <= lng <= 180.0:
        raise ValueError(f"longitude outside range: {lng}")

    scale = TILE_SIZE * (2**zoom)
    x = (lng + 180.0) / 360.0 * scale
    sin_lat = math.sin(math.radians(lat))
    y = (0.5 - math.log((1.0 + sin_lat) / (1.0 - sin_lat)) / (4.0 * math.pi)) * scale
    return x, y


def world_to_lat_lng(x: float, y: float, zoom: float) -> tuple[float, float]:
    """Unproject world pixels at a zoom level into Web Mercator coordinates."""
    scale = TILE_SIZE * (2**zoom)
    lng = x / scale * 360.0 - 180.0
    mercator_y = math.pi - 2.0 * math.pi * y / scale
    lat = math.degrees(math.atan(math.sinh(mercator_y)))
    return clamp(lat, -MAX_MERCATOR_LAT, MAX_MERCATOR_LAT), clamp(lng, -180.0, 180.0)


@dataclass(frozen=True, order=True)
class TileCoord:
    z: int
    x: int
    y: int

    @property
    def url_path(self) -> str:
        return f"/tiles/{self.z}/{self.x}/{self.y}.png"


def scaled_tile_path(tile: TileCoord, device_pixel_ratio: float) -> str:
    """Return the raster tile path for a device pixel ratio."""
    if device_pixel_ratio <= 0:
        raise ValueError("device pixel ratio must be positive")
    suffix = "@2x" if device_pixel_ratio >= 1.5 else ""
    return f"/tiles/{tile.z}/{tile.x}/{tile.y}{suffix}.png"


def rate_limit_retry_delay(retry_after: str | None, attempt: int) -> float:
    """Return the deterministic delay before retrying a 429 response."""
    if attempt < 1:
        raise ValueError("attempt must be positive")
    if retry_after is not None:
        return max(0.0, float(retry_after))
    return float(min(2**attempt, 30))


@dataclass
class MapCamera:
    center_lat: float
    center_lng: float
    zoom: float
    viewport_width: int = 800
    viewport_height: int = 600
    min_zoom: float = 2.0
    max_zoom: float = 17.0
    wrap: bool = False
    events: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.zoom = clamp(self.zoom, self.min_zoom, self.max_zoom)
        self._clamp_center()

    def _clamp_center(self) -> None:
        self.center_lat = clamp(self.center_lat, -MAX_MERCATOR_LAT, MAX_MERCATOR_LAT)
        if self.wrap:
            self.center_lng = normalize_lng(self.center_lng)
        else:
            self.center_lng = clamp(self.center_lng, -180.0, 180.0)

    def center_world(self) -> tuple[float, float]:
        return lat_lng_to_world(self.center_lat, self.center_lng, self.zoom)

    def set_center(self, lat: float, lng: float, event: bool = True) -> None:
        self.center_lat = lat
        self.center_lng = lng
        self._clamp_center()
        if event:
            self.events.append("moveend")

    def pan_pixels(self, dx: float, dy: float) -> None:
        """Pan by screen pixels; positive dx means the pointer moved right."""
        center_x, center_y = self.center_world()
        lat, lng = world_to_lat_lng(center_x - dx, center_y - dy, self.zoom)
        self.set_center(lat, lng)

    def zoom_at(self, focal_x: float, focal_y: float, zoom_delta: float) -> float:
        """Zoom around a viewport point and return the applied zoom delta."""
        old_zoom = self.zoom
        new_zoom = clamp(old_zoom + zoom_delta, self.min_zoom, self.max_zoom)
        applied = new_zoom - old_zoom
        if applied == 0:
            self.events.append("zoomclamp")
            return 0.0

        center_x, center_y = self.center_world()
        offset_x = focal_x - self.viewport_width / 2.0
        offset_y = focal_y - self.viewport_height / 2.0
        focal_lat, focal_lng = world_to_lat_lng(center_x + offset_x, center_y + offset_y, old_zoom)

        self.zoom = new_zoom
        focal_world_x, focal_world_y = lat_lng_to_world(focal_lat, focal_lng, new_zoom)
        center_lat, center_lng = world_to_lat_lng(focal_world_x - offset_x, focal_world_y - offset_y, new_zoom)
        self.set_center(center_lat, center_lng, event=False)
        self.events.append("zoomend")
        return applied

    def zoom_in(self) -> float:
        return self.zoom_at(self.viewport_width / 2.0, self.viewport_height / 2.0, 1.0)

    def zoom_out(self) -> float:
        return self.zoom_at(self.viewport_width / 2.0, self.viewport_height / 2.0, -1.0)

    def fly_to(self, lat: float, lng: float, zoom: float) -> None:
        self.zoom = clamp(zoom, self.min_zoom, self.max_zoom)
        self.set_center(lat, lng, event=False)
        self.events.append("flyend")

    def resize(self, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("viewport dimensions must be positive")
        self.viewport_width = width
        self.viewport_height = height
        self.events.append("invalidate_size")

    def visible_tiles(self) -> list[TileCoord]:
        z = int(math.floor(self.zoom))
        center_x, center_y = self.center_world()
        min_x = center_x - self.viewport_width / 2.0
        max_x = center_x + self.viewport_width / 2.0
        min_y = center_y - self.viewport_height / 2.0
        max_y = center_y + self.viewport_height / 2.0
        max_tile = (2**z) - 1

        x0 = math.floor(min_x / TILE_SIZE)
        x1 = math.floor(max_x / TILE_SIZE)
        y0 = clamp(math.floor(min_y / TILE_SIZE), 0, max_tile)
        y1 = clamp(math.floor(max_y / TILE_SIZE), 0, max_tile)

        tiles: list[TileCoord] = []
        for x in range(x0, x1 + 1):
            if self.wrap:
                xs = [x % (max_tile + 1)]
            elif 0 <= x <= max_tile:
                xs = [x]
            else:
                xs = []
            for wrapped_x in xs:
                for y in range(int(y0), int(y1) + 1):
                    tiles.append(TileCoord(z, wrapped_x, int(y)))
        return sorted(set(tiles))

    def screen_position(self, lat: float, lng: float) -> tuple[float, float]:
        marker_x, marker_y = lat_lng_to_world(lat, lng, self.zoom)
        center_x, center_y = self.center_world()
        if self.wrap:
            world_size = TILE_SIZE * (2**self.zoom)
            dx = marker_x - center_x
            if dx > world_size / 2.0:
                dx -= world_size
            elif dx < -world_size / 2.0:
                dx += world_size
        else:
            dx = marker_x - center_x
        return (
            self.viewport_width / 2.0 + dx,
            self.viewport_height / 2.0 + (marker_y - center_y),
        )

    def keyboard(self, key: str) -> str:
        step = 80.0
        if key == "ArrowLeft":
            self.pan_pixels(-step, 0.0)
            return "pan"
        if key == "ArrowRight":
            self.pan_pixels(step, 0.0)
            return "pan"
        if key == "ArrowUp":
            self.pan_pixels(0.0, -step)
            return "pan"
        if key == "ArrowDown":
            self.pan_pixels(0.0, step)
            return "pan"
        if key == "+":
            self.zoom_in()
            return "zoom"
        if key == "-":
            self.zoom_out()
            return "zoom"
        return "ignored"


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def midpoint(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def touch_action(pointer_count: int, capture_single_pointer: bool = True) -> str:
    """Resolve the owner of a touch gesture in a scrollable page."""
    if pointer_count == 1:
        return "map-pan" if capture_single_pointer else "page-scroll"
    if pointer_count == 2:
        return "map-pinch"
    return "ignored"


def pinch_zoom(
    camera: MapCamera,
    start_a: tuple[float, float],
    start_b: tuple[float, float],
    end_a: tuple[float, float],
    end_b: tuple[float, float],
    minimum_contact_distance: float = 10.0,
) -> bool:
    """Apply a pinch gesture; ignore nearly coincident contact points."""
    start_distance = distance(start_a, start_b)
    end_distance = distance(end_a, end_b)
    if start_distance < minimum_contact_distance or end_distance < minimum_contact_distance:
        camera.events.append("pinchignored")
        return False

    scale = end_distance / start_distance
    focal = midpoint(end_a, end_b)
    camera.zoom_at(focal[0], focal[1], math.log2(scale))
    return True


class TileLoader:
    """Small tile cache with generation cancellation, fallback and offline recovery."""

    def __init__(self, max_retries: int = 1) -> None:
        self.max_retries = max_retries
        self.generation = 0
        self.cache: dict[TileCoord, bytes] = {}
        self.failed: dict[TileCoord, int] = {}
        self.retry_counts: dict[TileCoord, int] = {}
        self.pending: dict[int, list[TileCoord]] = {}
        self.offline_queue: list[TileCoord] = []
        self.online = True

    def request_visible(self, camera: MapCamera) -> tuple[int, list[TileCoord]]:
        self.generation += 1
        tiles = camera.visible_tiles()
        if not self.online:
            missing = [tile for tile in tiles if tile not in self.cache]
            self.offline_queue.extend(tile for tile in missing if tile not in self.offline_queue)
            tiles = [tile for tile in tiles if tile in self.cache]
        self.pending[self.generation] = list(tiles)
        return self.generation, tiles

    def complete(self, generation: int, tile: TileCoord, status: int, body: bytes = b"") -> str:
        if generation != self.generation:
            return "stale-discarded"
        if tile in self.pending.get(generation, []):
            self.pending[generation].remove(tile)
        if status == 200:
            self.cache[tile] = body or b"png"
            self.failed.pop(tile, None)
            self.retry_counts.pop(tile, None)
            return "cached"

        self.failed[tile] = status
        retries = self.retry_counts.get(tile, 0)
        if retries < self.max_retries:
            self.retry_counts[tile] = retries + 1
            self.pending.setdefault(generation, []).append(tile)
            return "retry-queued"
        return "fallback"

    def go_offline(self) -> None:
        self.online = False

    def reconnect(self, camera: MapCamera) -> list[TileCoord]:
        self.online = True
        queued = list(dict.fromkeys(self.offline_queue))
        self.offline_queue.clear()
        visible = set(camera.visible_tiles())
        return [tile for tile in queued if tile in visible]

    def state_for(self, tile: TileCoord) -> str:
        if tile in self.cache:
            return "cached"
        if tile in self.failed and self.retry_counts.get(tile, 0) >= self.max_retries:
            return "fallback"
        if tile in self.failed:
            return "retrying"
        return "missing"
