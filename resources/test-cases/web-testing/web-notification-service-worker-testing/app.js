const swOracle = document.querySelector('#sw-oracle');
const pushOracle = document.querySelector('#push-oracle');
const swControlled = document.querySelector('#sw-controlled');
const swScope = document.querySelector('#sw-scope');
const pushTitle = document.querySelector('#push-title');
const pushUrl = document.querySelector('#push-url');
const cacheCount = document.querySelector('#cache-count');
const cacheList = document.querySelector('#cache-list');
const proofLog = document.querySelector('#proof-log');

function appendLog(text, kind = 'observed') {
  const item = document.createElement('li');
  item.dataset.kind = kind;
  item.textContent = text;
  proofLog.prepend(item);
  while (proofLog.children.length > 6) {
    proofLog.lastElementChild.remove();
  }
}

window.__proofAnnotate = (text) => appendLog(`capture: ${text}`, 'capture');

function setSwState(state, label) {
  swOracle.dataset.swState = state;
  swOracle.textContent = label;
}

function refreshControl(registration) {
  const controlled = Boolean(navigator.serviceWorker.controller);
  swControlled.dataset.controlled = String(controlled);
  swControlled.textContent = controlled ? 'true' : 'waiting';
  swScope.textContent = registration.scope;
  return controlled;
}

async function waitForControl(registration) {
  for (let attempt = 0; attempt < 30; attempt += 1) {
    if (refreshControl(registration)) return true;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  return false;
}

async function refreshCacheState() {
  const cache = await caches.open('shell-v1');
  const keys = await cache.keys();
  const paths = keys.map((request) => new URL(request.url).pathname);
  cacheCount.dataset.cacheCount = String(paths.length);
  cacheCount.textContent = `${paths.length} shell entries`;
  cacheList.replaceChildren(...paths.map((path) => {
    const item = document.createElement('li');
    item.textContent = path;
    return item;
  }));
  return paths;
}

navigator.serviceWorker.addEventListener('message', (event) => {
  if (event.data?.type !== 'push-rendered') return;
  pushOracle.dataset.pushState = 'rendered';
  pushOracle.dataset.lastTitle = event.data.title;
  pushOracle.dataset.lastUrl = event.data.url;
  pushOracle.textContent = `Rendered push: ${event.data.title}`;
  pushTitle.textContent = event.data.title;
  pushUrl.textContent = event.data.url;
  appendLog(`push-rendered observed: ${event.data.title} → ${event.data.url}`);
});

navigator.serviceWorker.addEventListener('controllerchange', async () => {
  const registration = await navigator.serviceWorker.getRegistration();
  if (registration) refreshControl(registration);
  appendLog('controllerchange observed');
});

if (!('serviceWorker' in navigator)) {
  setSwState('unsupported', 'Service workers are not supported in this browser.');
} else {
  navigator.serviceWorker.register('/sw.js')
    .then((registration) => {
      setSwState('registered', 'Service worker registered; waiting for activation.');
      appendLog('registration accepted by the browser');
      return navigator.serviceWorker.ready.then((ready) => ({ registration, ready }));
    })
    .then(async ({ registration }) => {
      setSwState('activated', 'Service worker activated.');
      const controlled = await waitForControl(registration);
      const cachedPaths = await refreshCacheState();
      appendLog(`activated; controlled=${controlled}; shell entries=${cachedPaths.length}`);
    })
    .catch((error) => {
      setSwState('error', `Service worker registration failed: ${error.message}`);
      appendLog(`registration error: ${error.message}`);
    });
}
