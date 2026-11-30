# Companion de casos de prueba de mapas y geolocalización

Companion determinista del artículo de QA Practices [Casos de Prueba de Mapas y Geolocalización](https://qapractices.com/es/test-cases/map-geolocation-feature-test-cases/).

La suite modela un buscador de tiendas tipo CityBites sin llamar a Google, Mapbox, un GPS físico ni ninguna API de pago. Cubre transiciones de permisos, clasificación de precisión, geocodificación, geocodificación inversa, orden por distancia, fallback de ruta, límites de peticiones, recuperación offline de teselas, saltos de GPS, coordenadas intercambiadas y distancia en el antimeridiano.

## Requisitos

- Python 3.10 o superior
- pip
- pytest 9.2.0 (fijado en `requirements.txt`)

No hace falta navegador, clave de API, hardware GPS ni acceso de red para los tests unitarios. El servidor mock opcional usa solo la biblioteca estándar de Python.

## Instalación

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecutar los tests

```bash
python -m pytest tests/ -q
```

Salida esperada:

```text
..................                                                       [100%]
18 passed
```

## Servidor mock opcional

Inicia el fixture HTTP determinista:

```bash
python mock_location_server.py --port 8766
```

Después consúltalo:

```bash
curl "http://127.0.0.1:8766/geocode?address=One%20Ferry%20Building%2C%20San%20Francisco%2C%20CA"
curl "http://127.0.0.1:8766/reverse?lat=40.7128&lng=-74.0060"
curl -i "http://127.0.0.1:8766/rate-limited-geocode"
```

La primera petición a `/rate-limited-geocode` devuelve HTTP 429 con `Retry-After: 2`; la siguiente devuelve HTTP 200. Reinicia el servidor para restablecer ese contador.

## Mapeo con los casos del artículo

| Caso del artículo | Test ejecutable |
|---|---|
| TC-GEO-001 Permiso concedido centra el mapa | `test_tc_geo_001_permission_grant_enables_precise_centering` |
| TC-GEO-002 Radio de precisión y confianza del pin | `test_tc_geo_002_accuracy_radius_controls_pin_confidence` |
| TC-GEO-003 Geocodificación exacta | `test_tc_geo_003_exact_address_geocodes_to_known_coordinates` |
| TC-GEO-004 Geocodificación inversa | `test_tc_geo_004_reverse_geocode_returns_address_for_known_coordinates` |
| TC-GEO-005 Lugares cercanos por distancia | `test_tc_geo_005_nearby_places_are_sorted_by_haversine_distance` |
| TC-GEO-006 Fallback de ruta por cierre | `test_tc_geo_006_road_closure_reroutes_with_longer_path` |
| TC-GEO-007 Fallback manual al denegar permiso | `test_tc_geo_007_permission_denied_uses_manual_fallback` |
| TC-GEO-008 Revocación detiene watch | `test_tc_geo_008_revoked_permission_stops_watch_updates` |
| TC-GEO-009 Timeout frente a no disponible | `test_tc_geo_009_timeout_and_unavailable_errors_are_distinct` |
| TC-GEO-010 Dirección ambigua | `test_tc_geo_010_ambiguous_address_returns_multiple_candidates` |
| TC-GEO-011 Dirección sin resultados | `test_tc_geo_011_unknown_address_returns_zero_results` |
| TC-GEO-012 Coordenadas inválidas o intercambiadas | `test_tc_geo_012_invalid_or_swapped_coordinates_are_rejected` |
| TC-GEO-013 Rate limit y Retry-After | `test_tc_geo_013_rate_limit_honors_retry_after_before_backoff` |
| TC-GEO-014 Recuperación offline de teselas | `test_tc_geo_014_offline_cache_recovers_only_visible_tiles` |
| TC-GEO-015 Salto imposible de GPS | `test_tc_geo_015_impossible_gps_jump_is_rejected` |
| TC-GEO-016 Fix de red con baja precisión | `test_tc_geo_016_low_accuracy_network_fix_is_not_precise` |
| TC-GEO-017 Distancia en antimeridiano | `test_tc_geo_017_antimeridian_uses_shortest_longitude_path` |
| TC-GEO-018 Permiso aproximado | `test_tc_geo_018_approximate_permission_uses_coarse_mode` |

## Qué queda fuera deliberadamente

El companion no valida gestos de pan/zoom, matemáticas de teselas Web Mercator, eventos de entrada o salida de geofencing ni un proveedor real de geocodificación. Esos escenarios ne
