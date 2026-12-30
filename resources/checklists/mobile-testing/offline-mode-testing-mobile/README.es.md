# Companion de PWA Offline Testing Checklist

Harness ejecutable de evidencia para **PWA Offline Testing Checklist: Mobile Network & Data** en qapractices.com.

El harness es pequeño a propósito, pero ejercita la parte que la mayoría de demos offline omiten: el servidor acepta una escritura, la respuesta se destruye antes de que llegue al navegador, la página se recarga o el perfil del navegador se reinicia, y el reintento todavía tiene que producir exactamente una mutación en el servidor.

## Qué demuestra

- Una escritura con clave cuya respuesta se pierde queda persistida en el outbox de IndexedDB.
- La entrada del outbox sobrevive a la recarga de la página y al reinicio del perfil de Chromium.
- Reintentar con la misma clave de idempotencia deja `mutationCount` en `1` y vacía el outbox.
- El control negativo sin clave de idempotencia crea `mutationCount: 2` después del reintento, así que el camino verde no es una tautología.
- Un service worker NetworkFirst sirve el shell cacheado después de cortar el plano de datos del servidor; una ruta nunca cacheada recibe el fallback offline diseñado y ofrece volver al contenido cacheado.
- Una actualización del service worker en el mismo origen mueve la caché de `mobile-offline-v1` a `mobile-offline-v2`, borra la caché obsoleta y preserva el outbox de IndexedDB.
- Un segundo control negativo con un handler `fetch` vacío pierde el shell después del mismo corte.

Los manifiestos medidos están en `evidence/`:

- `offline-write-replay-oracles.json`
- `offline-shell-fallback-oracles.json`
- `storage-durability-oracles.json`
- `cache-update-oracles.json`
- `unkeyed-negative-control-oracles.json`

## Ejecutar

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest tests -q
```

La suite abre Chrome del sistema en modo headless mediante Playwright. No necesita device farm ni proxy de red.

## Regenerar la evidencia

Desde el directorio del companion, escribe la reproducción bajo `runs/` para no pisar los manifiestos canónicos de `evidence/`:

```powershell
python capture_evidence.py `
  --video runs\offline-write-replay-evidence.mp4 `
  --json runs\offline-write-replay-oracles.json

python capture_supporting_evidence.py --out-dir runs\supporting
```

En Linux/macOS, usa las rutas relativas equivalentes con barras normales. Compara los JSON regenerados con los canónicos de `evidence/`; cópialos allí solo durante mantenimiento explícito. Los dos scripts necesitan `ffmpeg` en `PATH`; el script de evidencia adicional también escribe las capturas PNG publicadas.

## Por qué el servidor corta el plano de datos

La emulación offline del navegador sirve para `navigator.onLine`, pero no es un oráculo offline completo para service workers: las peticiones originadas por el worker no se comportan de forma consistente entre motores cuando solo hay emulación. Por eso el harness mantiene disponibles `__cut`, `__restore`, `__reset`, `__bump_sw` y `__state` como endpoints de control, mientras destruye las conexiones ordinarias del plano de datos cuando la red está caída. Así `fetch()` rechaza por la misma razón que en una pérdida real de red.

## Caso discriminable para verificación

Sabotear cualquiera de estos comportamientos tiene que hacer fallar la suite:

1. Quitar o ignorar la propagación de `Idempotency-Key` en `APP_JS`; el reintento con clave deja de deduplicar y `mutationCount` pasa de `1` a `2`.
2. Reemplazar el handler fetch por `self.addEventListener('fetch', () => {})`; `tests/test_offline_mobile_harness.py` ya ejecuta ese control negativo y espera que el shell desaparezca después del corte de red.
3. Dejar de versionar las cachés o de borrar las claves obsoletas durante la activación; el test de actualización entonces deja `mobile-offline-v1` junto a `mobile-offline-v2` o pierde entradas necesarias del shell.

## Archivos

- `offline_mobile_harness.py` — PWA embebida, service worker versionado, API con estado y plano de control para el corte de red.
- `tests/test_offline_mobile_harness.py` — oráculos positivos y negativos.
- `capture_evidence.py` — regenera la evidencia mp4 y JSON del replay de escritura.
- `capture_supporting_evidence.py` — regenera el vídeo de shell/fallback, las capturas de storage/caché y los manifiestos de apoyo.
- `evidence/` — manifiestos medidos copiados de la evidencia publicada.
- `requirements.txt` — dependencias Python fijadas.
