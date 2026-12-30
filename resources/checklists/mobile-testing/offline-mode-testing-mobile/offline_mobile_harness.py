"""Runnable offline-first PWA harness used by the mobile offline checklist."""

from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Iterator
from urllib.parse import parse_qs, urlparse

PAGE_STYLE = """
body{margin:0;font-family:system-ui,sans-serif;background:#0f172a;color:#e5e7eb}
main{padding:24px;max-width:980px;margin:auto}.panel{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:16px}
.card{background:#111827;border:1px solid #334155;border-radius:12px;padding:16px}h1{font-size:28px;margin:0 0 6px}h2{font-size:18px;color:#93c5fd;margin:0 0 10px}
button{display:block;width:100%;margin:8px 0;padding:11px;border:0;border-radius:8px;background:#2563eb;color:white;font-weight:700}button.secondary{background:#475569}
.status{font-size:20px;font-weight:800}.online{color:#34d399}.offline{color:#f87171}.muted{color:#94a3b8}.metric{font-size:26px;font-weight:800;color:#fbbf24}
pre{min-height:190px;white-space:pre-wrap;font:14px/1.5 Consolas,monospace;color:#d1d5db}
"""

INDEX_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="manifest" href="/manifest.webmanifest"><title>Offline write harness</title><style>""" + PAGE_STYLE + """</style></head>
<body><main data-testid="app-shell"><h1>Offline write harness</h1>
<p class="muted">The server accepts a write, drops the response, and the browser proves what happens on reload and replay.</p>
<div class="panel"><section class="card"><h2>Network and cache</h2>
<p>network: <span id="net-state" class="status">checking…</span></p>
<p>server data plane: <span id="server-state" class="status">checking…</span></p>
<p class="muted" id="sw-state">service worker: registering…</p><p class="muted" id="cache-state">caches: not read yet</p><p class="muted" id="storage-state">storage: not read yet</p>
</section><section class="card"><h2>Write oracle</h2>
<p>server mutations <span id="mutation-count" class="metric">0</span></p>
<p>IndexedDB outbox <span id="outbox-count" class="metric">0</span></p>
<p class="muted" id="sync-status">idle</p>
<button id="write-keyed">drop keyed response</button>
<button id="write-unkeyed" class="secondary">drop unkeyed response (negative control)</button>
<button id="flush-outbox" class="secondary">flush outbox</button>
</section></div><div class="card" style="margin-top:14px"><h2>Session log</h2><pre id="event-log">booting…</pre></div>
</main><script src="/app.js"></script></body></html>
"""

OFFLINE_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Offline fallback</title><style>""" + PAGE_STYLE + """</style></head>
<body><main data-testid="offline-banner"><h1>Offline fallback page</h1><section class="card"><h2>Designed fallback</h2>
<p class="status offline">network unreachable</p><p class="muted">This route was never cached. The service worker served /offline.html instead of a browser error.</p>
<p class="muted"><a href="/" style="color:#93c5fd">back to the cached shell</a></p></section></main>
<script>document.body.dataset.fallbackRendered='yes'</script></body></html>
"""

APP_JS = r"""
const DB_NAME = 'offline-mobile-write-harness'
const STORE = 'outbox'
function log(text) {
  const el = document.getElementById('event-log')
  const stamp = new Date().toISOString().slice(14, 23)
  el.textContent = `${el.textContent}\n${stamp}  ${text}`.trim()
}
function paintNetwork() {
  const el = document.getElementById('net-state')
  if (!el) return
  el.textContent = navigator.onLine ? 'online' : 'offline'
  el.className = 'status ' + (navigator.onLine ? 'online' : 'offline')
}
addEventListener('online', () => { paintNetwork(); log('browser event: online') })
addEventListener('offline', () => { paintNetwork(); log('browser event: offline') })
function openDb() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, 1)
    request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: 'id' })
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}
async function writeStore(mode, operation) {
  const db = await openDb()
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, mode)
    operation(tx.objectStore(STORE))
    tx.oncomplete = () => resolve()
    tx.onerror = () => reject(tx.error)
  })
}
const addOutbox = (entry) => writeStore('readwrite', (store) => store.put(entry))
const removeOutbox = (id) => writeStore('readwrite', (store) => store.delete(id))
async function listOutbox() {
  const db = await openDb()
  return new Promise((resolve, reject) => {
    const request = db.transaction(STORE, 'readonly').objectStore(STORE).getAll()
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}
async function serverState() {
  const response = await fetch('/__state', { cache: 'no-store' })
  return response.json()
}
async function refresh() {
  const entries = await listOutbox()
  document.getElementById('outbox-count').textContent = String(entries.length)
  document.body.dataset.outboxCount = String(entries.length)
  try {
    const state = await serverState()
    document.getElementById('mutation-count').textContent = String(state.mutationCount)
    document.body.dataset.mutationCount = String(state.mutationCount)
    document.body.dataset.serverNetworkUp = String(state.networkUp)
    const serverEl = document.getElementById('server-state')
    serverEl.textContent = state.networkUp ? 'up' : 'cut'
    serverEl.className = 'status ' + (state.networkUp ? 'online' : 'offline')
  } catch {
    document.getElementById('server-state').textContent = 'unknown'
    document.getElementById('sync-status').textContent = 'server unreachable; local outbox remains authoritative'
  }
  const keys = await caches.keys()
  document.getElementById('cache-state').textContent = 'caches: ' + (keys.join(' · ') || '(none)')
  if (navigator.storage && navigator.storage.estimate) {
    const estimate = await navigator.storage.estimate()
    document.getElementById('storage-state').textContent = `storage: usage ${estimate.usage || 0} bytes / quota ${estimate.quota || 0} bytes`
  }
}
async function postReport(entry, dropResponse) {
  const headers = { 'Content-Type': 'application/json' }
  if (entry.idempotencyKey) headers['Idempotency-Key'] = entry.idempotencyKey
  const suffix = dropResponse ? '?drop=1' : ''
  return fetch(`/api/reports${suffix}`, { method: 'POST', headers, body: JSON.stringify(entry.payload) })
}
async function submitWrite(keyed) {
  const idempotencyKey = keyed ? `report-${crypto.randomUUID()}` : null
  const entry = { id: crypto.randomUUID(), idempotencyKey, payload: { report: 'delay', keyed } }
  document.getElementById('sync-status').textContent = keyed ? 'submitting keyed write…' : 'submitting unkeyed negative control…'
  try {
    const response = await postReport(entry, true)
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    log('unexpected outcome: dropped-response request returned normally')
  } catch (error) {
    await addOutbox(entry)
    document.getElementById('sync-status').textContent = keyed ? 'response lost; write is pending in IndexedDB' : 'response lost; unkeyed write is pending'
    log(`${keyed ? 'keyed' : 'unkeyed'} response dropped; outbox write persisted`)
  }
  await refresh()
}
async function flushOutbox() {
  const entries = await listOutbox()
  let confirmed = 0
  for (const entry of entries) {
    try {
      const response = await postReport(entry, false)
      if (!response.ok) throw new Error(`HTTP ${response.status}`)
      const body = await response.json()
      await removeOutbox(entry.id)
      confirmed += 1
      log(`replay confirmed for ${entry.idempotencyKey || 'unkeyed write'}; deduplicated=${body.deduplicated}`)
    } catch (error) {
      document.getElementById('sync-status').textContent = 'replay failed; entries stay queued'
      log('replay failed; entries stay queued')
    }
  }
  if (confirmed === entries.length && entries.length) document.getElementById('sync-status').textContent = `confirmed ${confirmed} queued write(s)`
  await refresh()
}
async function boot() {
  paintNetwork()
  document.getElementById('write-keyed').addEventListener('click', () => submitWrite(true))
  document.getElementById('write-unkeyed').addEventListener('click', () => submitWrite(false))
  document.getElementById('flush-outbox').addEventListener('click', flushOutbox)
  if ('serviceWorker' in navigator) {
    await navigator.serviceWorker.register('/sw.js')
    await navigator.serviceWorker.ready
    document.getElementById('sw-state').textContent = 'service worker: active'
    document.body.dataset.swActive = 'yes'
    log('service worker active')
  }
  await refresh()
  log('shell rendered')
}
boot()
"""

SW_JS_TEMPLATE = r"""
const VERSION = 'mobile-offline-__VERSION__'
const PAGES = `pages-${VERSION}`
const ASSETS = `assets-${VERSION}`
const PRECACHE = ['/', '/index.html', '/offline.html', '/app.js', '/manifest.webmanifest']
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(PAGES).then((cache) => cache.addAll(PRECACHE)))
  self.skipWaiting()
})
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => ![PAGES, ASSETS].includes(key)).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  )
})
self.addEventListener('fetch', (event) => {
  const request = event.request
  const url = new URL(request.url)
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/__')) return
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (!response.ok) throw new Error(`HTTP ${response.status}`)
          const copy = response.clone()
          caches.open(PAGES).then((cache) => cache.put(request, copy))
          return response
        })
        .catch(() => caches.match(request).then((cached) => cached || caches.match('/offline.html')))
    )
    return
  }
  event.respondWith(
    caches.match(request).then((cached) => cached || fetch(request).then((response) => {
      const copy = response.clone()
      caches.open(ASSETS).then((cache) => cache.put(request, copy))
      return response
    }))
  )
})
"""


def service_worker_js(version: str) -> str:
    return SW_JS_TEMPLATE.replace("__VERSION__", version)

MANIFEST = json.dumps({
    "name": "Offline write harness",
    "short_name": "Offline writes",
    "start_url": "/",
    "scope": "/",
    "display": "standalone",
    "background_color": "#0f172a",
    "theme_color": "#0f172a",
    "icons": [],
})


class OfflineMobileHarness:
    """Small stateful server with a mutable data plane and idempotent write API."""

    def __init__(self, empty_sw: bool = False):
        self.network_up = True
        self.empty_sw = empty_sw
        self.sw_version = "v1"
        self.reset()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def send_body(self, body, content_type="text/plain; charset=utf-8", status=200):
                data = body.encode("utf-8") if isinstance(body, str) else body
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Service-Worker-Allowed", "/")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def cut_connection(self):
                self.connection.close()

            def do_GET(self):
                parsed = urlparse(self.path)
                if parsed.path == "/__state":
                    self.send_body(json.dumps(outer.state()), "application/json")
                    return
                if parsed.path.startswith("/__"):
                    self.send_body("not found", status=404)
                    return
                if not outer.network_up:
                    self.cut_connection()
                    return
                if parsed.path in ("/", "/index.html"):
                    self.send_body(INDEX_HTML, "text/html; charset=utf-8")
                elif parsed.path == "/offline.html":
                    self.send_body(OFFLINE_HTML, "text/html; charset=utf-8")
                elif parsed.path == "/app.js":
                    self.send_body(APP_JS, "text/javascript; charset=utf-8")
                elif parsed.path == "/sw.js":
                    self.send_body('self.addEventListener("fetch",()=>{})\n' if outer.empty_sw else service_worker_js(outer.sw_version), "text/javascript; charset=utf-8")
                elif parsed.path == "/manifest.webmanifest":
                    self.send_body(MANIFEST, "application/manifest+json")
                elif parsed.path == "/never-cached":
                    self.send_body("<!doctype html><html><body><h1>never cached route</h1></body></html>", "text/html; charset=utf-8")
                else:
                    self.send_body("not found", status=404)

            def do_POST(self):
                parsed = urlparse(self.path)
                if parsed.path == "/__cut":
                    outer.network_up = False
                    self.send_body("cut")
                    return
                if parsed.path == "/__restore":
                    outer.network_up = True
                    self.send_body("restored")
                    return
                if parsed.path == "/__reset":
                    outer.reset()
                    self.send_body(json.dumps(outer.state()), "application/json")
                    return
                if parsed.path == "/__bump_sw":
                    outer.bump_sw_version()
                    self.send_body(json.dumps(outer.state()), "application/json")
                    return
                if not outer.network_up:
                    self.cut_connection()
                    return
                if parsed.path != "/api/reports":
                    self.send_body("not found", status=404)
                    return
                length = int(self.headers.get("Content-Length", "0"))
                raw_payload = self.rfile.read(length).decode("utf-8") if length else "{}"
                key = self.headers.get("Idempotency-Key")
                if not key:
                    outer.anonymous_writes += 1
                    key = f"anonymous-{outer.anonymous_writes}"
                deduplicated = key in outer.writes
                if not deduplicated:
                    outer.writes[key] = raw_payload
                    outer.mutation_count += 1
                query = parse_qs(parsed.query)
                if query.get("drop") == ["1"] and not deduplicated:
                    self.cut_connection()
                    return
                self.send_body(json.dumps({
                    "accepted": True,
                    "deduplicated": deduplicated,
                    "mutationCount": outer.mutation_count,
                }), "application/json")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_port}"

    def bump_sw_version(self) -> None:
        self.sw_version = f"v{int(self.sw_version[1:]) + 1}"

    def reset(self) -> None:
        self.writes: dict[str, str] = {}
        self.mutation_count = 0
        self.anonymous_writes = 0

    def state(self) -> dict[str, object]:
        return {
            "networkUp": self.network_up,
            "mutationCount": self.mutation_count,
            "writeKeys": sorted(self.writes),
            "anonymousWrites": self.anonymous_writes,
            "serviceWorkerVersion": self.sw_version,
        }

    def __enter__(self) -> "OfflineMobileHarness":
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


@contextmanager
def harness(empty_sw: bool = False) -> Iterator[OfflineMobileHarness]:
    with OfflineMobileHarness(empty_sw=empty_sw) as server:
        yield server
