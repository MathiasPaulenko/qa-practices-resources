# Casos de prueba de service worker y web push — Companion

Companion de [Casos de prueba de service worker y web push](https://qapractices.com/es/test-cases/web-notification-service-worker-testing/) ([English version](https://qapractices.com/test-cases/web-notification-service-worker-testing/)).

## Qué incluye

- `sw.js` — un service worker fixture real que implementa los handlers que el artículo prueba: precache en `install`, purga de caché + `clients.claim()` en `activate`, fallback offline en `fetch`, `push` → `showNotification` dentro de `waitUntil`, enrutado de `notificationclick` y beacon de `notificationclose`.
- `index.html`, `app.js`, `app.css`, `offline.html`, `serve.mjs` — el fixture visual controlado y el servidor estático que exponen control del service worker, scope, estado del oracle push, entradas del shell cacheado y fallback offline en un navegador.
- `tests/sw-push.spec.js` — el harness de Playwright/CDP. Captura `registrationId` desde `ServiceWorker.workerRegistrationUpdated` comparando `scopeURL`, entrega pushes sintéticos reales con `ServiceWorker.deliverPushMessage`, comprueba el fallback de payload malformado y verifica navegación offline controlada.
- `sw_lifecycle.py` — modelo solo-stdlib de los estados del lifecycle y del pipeline push: activación del primer registro, estado waiting en updates, rechazo en contexto inseguro, precache en install, purga de caché en activate, detección de update atascado, validación de payload, expiración 410 de suscripción y limpieza en opt-out.
- `tests/test_sw_lifecycle.py` — suite pytest; cada test lleva el nombre del `TC-xx` que cubre, así un fallo apunta directo al escenario.
- `evidence/playwright-cdp-run.txt` y `evidence/pytest-lifecycle-run.txt` — transcripts normalizados de las pruebas de navegador y del modelo; las duraciones se sustituyen para que los archivos sean estables entre corridas.
- `evidence/visual/` — evidencia reproducible de navegador: capturas WebP desktop/mobile, un mp4 corto de la secuencia CDP-push y un manifiesto JSON con datos de navegador/versión, estado observado, hashes de fuentes y hashes de artefactos.

## Ejecutar

Bastan Python 3.11+ y Node.js 20+:

```bash
python -m pip install -r requirements.txt
npm install
npx playwright install chromium
npm run test:model
npm run test:browser
```

Regenera los transcripts normalizados después de cambiar el harness:

```bash
npm run proof
```

Regenera la evidencia visual cuando cambie la UI del fixture o el oracle del navegador. Este comando también necesita `ffmpeg` y `ffprobe` en `PATH`:

```bash
npm run proof:visual
```

## Frontera de navegador medida

El proyecto usa `channel: 'chromium'` a propósito. Medido en esta máquina con Playwright 1.66.1, el headless shell por defecto reporta `Notification.permission === 'denied'` incluso después de `grantPermissions(['notifications'])`; entonces `showNotification` lanza `No notification permission has been granted for this origin`. El Chromium completo en modo headless sí respeta el permiso. Esa diferencia decide si el test CDP ejercita el handler real o falla por el motivo equivocado.

`ServiceWorker.deliverPushMessage` solo existe en Chromium y no necesita suscripción push, clave VAPID ni push service. Inyecta el mensaje desde el evento en adelante, que es exactamente la parte del pipeline que controla la aplicación. La entrega del proveedor, el cifrado y la expiración de suscripciones quedan fuera de este harness.

## Puntos de discriminación

El harness está pensado para fallar cuando desaparece el comportamiento que certifica:

- Quita `cache.addAll(SHELL)` del `install` y `TC-09/10` falla porque el shell no queda precacheado.
- Cambia el valor por defecto del payload malformado en el handler `push` y `TC-05` falla en el fallback `New update`.
- Quita la rama `catch` offline del `fetch` y `TC-14` falla en vez de servir `offline.html`.
- Quita o renombra el oracle `postMessage` `push-rendered` y los tests de entrega CDP agotan timeout aunque el evento push siga disparándose.

En el modelo Python, `handle_push(..., wait_until=False)` es el control negativo de un worker que puede terminarse antes de que `showNotification` resuelva.

## Notas

- El primer service worker registrado se activa después de install; no espera a un titular que no existe. El estado waiting pertenece a los updates mientras un worker antiguo sigue activo. La suite pytest codifica esa distinción porque, si se modela mal, los tests de update no se pueden interpretar.
- En iOS, el web push solo funciona para PWAs instaladas en la Home Screen desde iOS 16.4 — ver TC-18 del artículo.
