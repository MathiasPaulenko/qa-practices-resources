import http from 'node:http';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const PORT = Number(process.env.PORT || 4173);
const state = { settingsSaves: 0 };
const fixtureDir = dirname(fileURLToPath(import.meta.url));

function parseCookies(req) {
  return Object.fromEntries((req.headers.cookie || '').split(';').filter(Boolean).map((part) => {
    const index = part.indexOf('=');
    return [part.slice(0, index).trim(), decodeURIComponent(part.slice(index + 1).trim())];
  }));
}

function send(res, status, body, headers = {}) {
  res.writeHead(status, { 'Content-Type': 'text/html; charset=utf-8', ...headers });
  res.end(body);
}

function redirect(res, location, status = 303, headers = {}) {
  res.writeHead(status, { Location: location, ...headers });
  res.end();
}

function shell(mode) {
  return `<!doctype html>
<html lang="en" data-fixture-mode="${mode}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>TaskFlow history fixture</title>
  <link rel="stylesheet" href="/fixture/style.css">
</head>
<body>
  <nav aria-label="Fixture navigation">
    <a data-nav href="/dashboard">Dashboard</a>
    <a data-nav href="/projects/alpha?view=board">Alpha board</a>
    <a data-nav href="/settings/account">Account settings</a>
  </nav>
  <main id="app" data-testid="app-shell">Loading</main>
  <script src="/fixture/app.js"></script>
</body>
</html>`;
}

function loginHtml() {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TaskFlow login</title></head><body>
<h1 data-testid="login-title">Sign in to TaskFlow</h1>
<form method="post" action="/login" data-testid="login-form">
  <label>Email <input name="email" type="email" value="qa@taskflow.local"></label>
  <label>Password <input name="password" type="password" value="ValidPass123!"></label>
  <button type="submit">Sign in</button>
</form>
</body></html>`;
}

function notFoundHtml() {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Task not found</title></head><body>
<h1 data-testid="missing-title">404 — task deleted</h1><p>The requested task no longer exists.</p><a href="/dashboard">Return to dashboard</a>
</body></html>`;
}

function externalHtml() {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>External documentation fixture</title></head><body>
<h1 data-testid="external-title">External documentation fixture</h1><p>This page intentionally lives on another host name.</p>
</body></html>`;
}

async function readBody(req) {
  let body = '';
  for await (const chunk of req) body += chunk;
  return new URLSearchParams(body);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);
  const cookies = parseCookies(req);
  const mode = cookies.qap_fixture_mode === 'broken' ? 'broken' : 'correct';
  const cacheMode = cookies.qap_cache_mode === 'unsafe' ? 'unsafe' : 'no-store';
  const authenticated = cookies.qap_session === 'valid';

  if (url.pathname === '/fixture/app.js') {
    res.writeHead(200, { 'Content-Type': 'text/javascript; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(readFileSync(join(fixtureDir, 'app.js'), 'utf8').replaceAll('__PORT__', String(PORT)));
    return;
  }
  if (url.pathname === '/fixture/style.css') {
    res.writeHead(200, { 'Content-Type': 'text/css; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(readFileSync(join(fixtureDir, 'style.css'), 'utf8'));
    return;
  }
  if (url.pathname === '/__health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true }));
    return;
  }
  if (url.pathname === '/__state') {
    res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
    res.end(JSON.stringify(state));
    return;
  }
  if (url.pathname === '/__reset' && req.method === 'POST') {
    state.settingsSaves = 0;
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true }));
    return;
  }
  if (url.pathname === '/__mode/correct' || url.pathname === '/__mode/broken') {
    const value = url.pathname.endsWith('broken') ? 'broken' : 'correct';
    redirect(res, '/dashboard', 303, { 'Set-Cookie': `qap_fixture_mode=${value}; Path=/; SameSite=Lax` });
    return;
  }
  if (url.pathname === '/__cache/no-store' || url.pathname === '/__cache/unsafe') {
    const value = url.pathname.endsWith('unsafe') ? 'unsafe' : 'no-store';
    redirect(res, '/dashboard', 303, { 'Set-Cookie': `qap_cache_mode=${value}; Path=/; SameSite=Lax` });
    return;
  }
  if (url.pathname === '/external') {
    send(res, 200, externalHtml(), { 'Cache-Control': 'no-store' });
    return;
  }
  if (url.pathname === '/login') {
    if (req.method === 'GET') {
      if (authenticated && mode === 'correct') {
        redirect(res, '/dashboard');
        return;
      }
      send(res, 200, loginHtml(), { 'Cache-Control': 'no-store' });
      return;
    }
    if (req.method === 'POST') {
      const body = await readBody(req);
      if (body.get('email') === 'qa@taskflow.local' && body.get('password') === 'ValidPass123!') {
        redirect(res, '/dashboard', 303, { 'Set-Cookie': 'qap_session=valid; Path=/; SameSite=Lax' });
        return;
      }
      send(res, 401, '<h1>Invalid credentials</h1>', { 'Cache-Control': 'no-store' });
      return;
    }
  }
  if (url.pathname === '/logout') {
    redirect(res, '/login', 303, { 'Set-Cookie': 'qap_session=; Path=/; Max-Age=0; SameSite=Lax' });
    return;
  }
  if (!authenticated) {
    redirect(res, '/login');
    return;
  }
  if (url.pathname === '/projects/legacy') {
    redirect(res, '/projects/alpha?view=board', 301);
    return;
  }
  if (url.pathname === '/projects/alpha/tasks/999') {
    send(res, 404, notFoundHtml(), { 'Cache-Control': 'no-store' });
    return;
  }
  if (url.pathname === '/settings/account' && req.method === 'POST') {
    await readBody(req);
    state.settingsSaves += 1;
    if (mode === 'correct') {
      redirect(res, '/settings/account?saved=true', 303, { 'Cache-Control': 'no-store' });
    } else {
      send(res, 200, '<h1 data-testid="post-result">Settings saved without redirect</h1>', { 'Cache-Control': 'no-store' });
    }
    return;
  }

  const appRoutes = ['/', '/dashboard', '/projects/alpha', '/projects/alpha/tasks/301', '/settings/account'];
  if (req.method === 'GET' && appRoutes.includes(url.pathname)) {
    const cacheHeader = cacheMode === 'unsafe' ? 'private, max-age=0' : 'no-store';
    send(res, 200, shell(mode), { 'Cache-Control': cacheHeader });
    return;
  }
  send(res, 404, notFoundHtml(), { 'Cache-Control': 'no-store' });
});

server.listen(PORT, () => {
  console.log(`TaskFlow history fixture listening on http://localhost:${PORT}`);
});
