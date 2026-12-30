# PWA Offline Testing Checklist Companion

Runnable evidence harness for **PWA Offline Testing Checklist: Mobile Network & Data** on qapractices.com.

The harness is deliberately small, but it exercises the part most offline demos skip: the server accepts a write, the response is destroyed before the browser receives it, the browser reloads or restarts, and the replay must still produce exactly one server mutation.

## What it proves

- A keyed write whose response is lost is persisted in the IndexedDB outbox.
- The outbox entry survives a page reload and a Chromium profile restart.
- Replaying the same idempotency key leaves `mutationCount` at `1` and empties the outbox.
- The negative control without an idempotency key creates `mutationCount: 2` after replay, so the green path is not a tautology.
- A NetworkFirst service worker serves the cached shell after the server-side data plane is cut; a never-cached route receives the designed offline fallback and links back to cached content.
- A same-origin service-worker update moves the cache from `mobile-offline-v1` to `mobile-offline-v2`, deletes the obsolete cache and preserves the IndexedDB outbox.
- A second negative control with an empty `fetch` handler loses the shell after the same cut.

Measured manifests live in `evidence/`:

- `offline-write-replay-oracles.json`
- `offline-shell-fallback-oracles.json`
- `storage-durability-oracles.json`
- `cache-update-oracles.json`
- `unkeyed-negative-control-oracles.json`

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest tests -q
```

The suite launches system Chrome headless through Playwright. It does not need a device farm or a network proxy.

## Recapture the evidence

From the companion directory, write the reproduction under `runs/` so it never overwrites the canonical manifests in `evidence/`:

```powershell
python capture_evidence.py `
  --video runs\offline-write-replay-evidence.mp4 `
  --json runs\offline-write-replay-oracles.json

python capture_supporting_evidence.py --out-dir runs\supporting
```

On Linux/macOS, use the corresponding forward-slash relative paths. Compare the regenerated JSON files with the canonical files in `evidence/`; copy them there only during explicit maintenance. Both scripts require `ffmpeg` on `PATH`; the supporting script also writes the published PNG screenshots.

## Why the server cuts the data plane

Browser offline emulation is useful for `navigator.onLine`, but it is not a complete offline oracle for service workers: requests started by the worker do not behave consistently across browser engines under emulation. The harness therefore keeps `__cut`, `__restore`, `__reset`, `__bump_sw` and `__state` available as control-plane endpoints while destroying ordinary data-plane connections when the network is down. That makes `fetch()` reject for the same reason it does in a real network drop.

## Discriminable case for verification

Sabotage any of these behaviors and the suite must fail:

1. Remove or ignore the `Idempotency-Key` propagation in `APP_JS`; the keyed replay stops deduplicating and `mutationCount` becomes `2` instead of `1`.
2. Replace the fetch handler with `self.addEventListener('fetch', () => {})`; `tests/test_offline_mobile_harness.py` already runs that negative control and expects the shell to disappear after the network cut.
3. Stop versioning cache names or removing obsolete keys during activation; the update test then leaves `mobile-offline-v1` beside `mobile-offline-v2` or loses the required shell entries.

## Files

- `offline_mobile_harness.py` — embedded PWA, versioned service worker, stateful API and network-cut control plane.
- `tests/test_offline_mobile_harness.py` — positive and negative oracles.
- `capture_evidence.py` — regenerates the write-replay mp4 and JSON evidence.
- `capture_supporting_evidence.py` — regenerates the shell-fallback video, storage/cache screenshots and supporting manifests.
- `evidence/` — measured manifests copied from the published evidence.
- `requirements.txt` — pinned Python dependencies.
