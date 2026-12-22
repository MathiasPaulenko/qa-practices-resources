# Guía de Pruebas de Rendimiento Móvil — Scripts Companion

Scripts companion de la [Guía de Pruebas de Rendimiento Móvil](https://qapractices.com/es/documentation/mobile-performance-testing/) en QAPractices.com.

## Scripts

| Archivo | Lenguaje | Qué hace |
| --- | --- | --- |
| `scripts/cold-start.sh` | Bash | Mide el arranque en frío nativo de Android con `adb shell am start -W`, corre 20 iteraciones y reporta P50/P95. |
| `tests/cold-start.spec.ts` | TypeScript | Spec de Playwright que mide el primer paint significativo de un shell WebView/PWA y aserta P95 < 2000 ms. |
| `tests/jank.spec.ts` | TypeScript | Spec de Playwright que recopila duraciones de frame con deltas de `requestAnimationFrame` durante scroll y aserta P95 < 16,67 ms. |
| `android/SyncWorkManager.kt` | Kotlin | Sync periódico con WorkManager, backoff exponencial y restricciones que cuidan la batería. |
| `ios/BackgroundSync.swift` | Swift | Registro, agendado y handler de `BGAppRefreshTask` con rate limiting. |
| `.github/workflows/mobile-perf.yml` | YAML | Job de CI que corre la suite de arranque en frío, calcula P95 y rompe el build sobre el umbral. |

## Requisitos

- Android SDK Platform-Tools (`adb`) y un build debuggable para los scripts shell
- Node 20+, `@playwright/test` 1.47.x
- Un dispositivo conectado o emulador para `scripts/cold-start.sh`; un device farm para cifras reales

## Uso

```bash
# 1. Arranque en frío nativo (20 iteraciones, P95)
./scripts/cold-start.sh com.example.app com.example.app/.MainActivity

# 2. Primer paint significativo WebView / PWA
npx playwright test tests/cold-start.spec.ts --repeat-each=20

# 3. Frame timing durante scroll
npx playwright test tests/jank.spec.ts
```

Reemplaza `com.example.app` y las URLs de staging por tu paquete y entorno antes de ejecutar. Todos los placeholders están marcados en el código.
