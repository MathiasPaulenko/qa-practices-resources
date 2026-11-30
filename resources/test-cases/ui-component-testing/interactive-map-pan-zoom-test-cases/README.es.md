# Casos de Prueba de Pan y Zoom en Mapas — Companion

Recurso complementario de [Casos de Prueba de Pan y Zoom en Mapas Interactivos](https://qapractices.com/es/test-cases/interactive-map-pan-zoom-test-cases/).

## Contenido

- `map_engine.py` — modelo determinista de cámara Web Mercator con arrastre, zoom al punto focal, escala de pellizco, límites, teclado, cálculo de teselas, cancelación por generación, recuperación offline y proyección de marcadores.
- `tile_server.py` — servidor local de teselas que devuelve PNG deterministas hasta zoom 17, un 404 JSON por encima de ese límite, una sonda 429 JSON en zoom 19 y respuestas retina `@2x`.
- `map_fixture.html` — fixture de navegador sin dependencias para comprobaciones manuales de arrastre, rueda, pellizco, teclado, redimensionado, fly-to y fallos de teselas. Espera el servidor local en el puerto 8765.
- `tests/test_map_engine.py` — versiones ejecutables de los dieciocho casos del artículo.
- `tests/test_tile_server.py` — comprobación de integración del contrato del servidor local.

## Requisitos

- Python 3.10+
- pip

## Ejecutar las comprobaciones automáticas

```bash
cd resources/test-cases/ui-component-testing/interactive-map-pan-zoom-test-cases
pip install -r requirements.txt
python -m pytest tests/ -q
```

Resultado esperado: `21 passed`.

## Ejecutar el fixture manual en navegador

Terminal 1:

```bash
python tile_server.py --port 8765
```

Después abre `map_fixture.html` en un navegador. Arrastra el mapa, usa la rueda del ratón, pulsa los botones de zoom, usa las flechas del teclado y redimensiona la ventana. En un dispositivo táctil, arrastra con un dedo y haz pellizco con dos. El fixture es local a propósito: nunca llama a un proveedor de teselas en producción.

Comprobación rápida:

```bash
curl -I http://127.0.0.1:8765/tiles/13/1309/3166.png
curl -i http://127.0.0.1:8765/tiles/18/0/0.png
```

La primera respuesta debe ser `200 OK` con `Content-Type: image/png`; la segunda debe ser `404` con un cuerpo JSON.

## Correspondencia de casos

El módulo pytest refleja los identificadores `TC-MAP-001` a `TC-MAP-018` del artículo. Las tres comprobaciones adicionales cubren el round trip de Web Mercator, helpers deterministas de throttling/retina y el contrato del servidor de teselas. El modelo no sustituye una prueba en navegador real: sirve para hacer deterministas las aserciones; después automatiza los gestos más arriesgados con Playwright 1.65.1 o una device cloud cuando el mapa exista en una aplicación real.
