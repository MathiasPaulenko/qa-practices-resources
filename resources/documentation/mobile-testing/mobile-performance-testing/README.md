# Mobile Performance Testing Guide — Companion Scripts

Companion scripts for the [Mobile Performance Testing Guide](https://qapractices.com/documentation/mobile-performance-testing/) on QAPractices.com.

## Scripts

| File | Language | What it does |
| --- | --- | --- |
| `scripts/cold-start.sh` | Bash | Measures native Android cold start via `adb shell am start -W`, runs 20 iterations and reports P50/P95. |
| `tests/cold-start.spec.ts` | TypeScript | Playwright spec that measures first meaningful paint for a WebView/PWA shell and asserts P95 < 2000 ms. |
| `tests/jank.spec.ts` | TypeScript | Playwright spec that collects frame durations via `requestAnimationFrame` deltas while scrolling and asserts P95 < 16.67 ms. |
| `android/SyncWorkManager.kt` | Kotlin | WorkManager periodic sync with exponential backoff and battery-aware constraints. |
| `ios/BackgroundSync.swift` | Swift | `BGAppRefreshTask` registration, scheduling and handler with rate limiting. |
| `.github/workflows/mobile-perf.yml` | YAML | CI job that runs the cold-start suite, computes P95 and fails the build above the threshold. |

## Requirements

- Android SDK Platform-Tools (`adb`) and a debuggable build for the shell scripts
- Node 20+, `@playwright/test` 1.47.x
- A connected device or emulator for `scripts/cold-start.sh`; a device farm for meaningful numbers

## Usage

```bash
# 1. Native cold start (20 iterations, P95)
./scripts/cold-start.sh com.example.app com.example.app/.MainActivity

# 2. WebView / PWA first meaningful paint
npx playwright test tests/cold-start.spec.ts --repeat-each=20

# 3. Frame timing during scroll
npx playwright test tests/jank.spec.ts
```

Replace `com.example.app` and the staging URLs with your package and environment before running. All placeholders are marked in the code.
