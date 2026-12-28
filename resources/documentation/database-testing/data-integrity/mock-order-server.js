// Minimal UI/API fixture for order-total.spec.ts.
// Healthy mode renders the API total. Set DISPLAY_TOTAL to corrupt the UI.
const http = require('node:http');

const PORT = Number(process.env.PORT || 4317);
const API_TOTAL = 142.37;
const DISPLAY_TOTAL = process.env.DISPLAY_TOTAL ? Number(process.env.DISPLAY_TOTAL) : API_TOTAL;

const page = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Order 42 — integrity fixture</title>
    <style>
      :root { color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
      body { margin: 0; background: #eef3f8; color: #17202a; }
      main { box-sizing: border-box; width: min(920px, calc(100vw - 48px)); margin: 48px auto; }
      .eyebrow { color: #52606d; font-size: 13px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
      h1 { margin: 10px 0 24px; font-size: 42px; line-height: 1.1; }
      .card { background: #fff; border: 1px solid #d9e2ec; border-radius: 18px; box-shadow: 0 18px 50px rgb(23 32 42 / 10%); padding: 28px; }
      .lanes { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
      .lane { border: 1px solid #d9e2ec; border-radius: 14px; padding: 20px; background: #f8fafc; }
      .lane dt { color: #687684; font-size: 13px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
      .lane dd { margin: 10px 0 0; font-size: 42px; font-weight: 800; letter-spacing: -.03em; }
      .payload { margin-top: 18px; border-radius: 14px; background: #111827; color: #d1fae5; padding: 18px; font: 15px/1.5 ui-monospace, SFMono-Regular, Consolas, monospace; white-space: pre-wrap; }
      .note { color: #52606d; font-size: 14px; line-height: 1.5; margin: 18px 4px 0; }
      [data-integrity-state="mismatch"] .lane:first-child { border-color: #f59e0b; background: #fffbeb; }
      [data-integrity-state="mismatch"] .lane:first-child dd { color: #b45309; }
      [data-integrity-state="match"] .lane:first-child dd { color: #047857; }
    </style>
  </head>
  <body>
    <main>
      <div class="eyebrow">UI/API integrity fixture</div>
      <h1>Order 42</h1>
      <section class="card" aria-label="Order total comparison">
        <dl class="lanes">
          <div class="lane">
            <dt>Rendered total</dt>
            <dd data-testid="order-total">loading</dd>
          </div>
          <div class="lane">
            <dt>API response total</dt>
            <dd data-testid="api-total">waiting</dd>
          </div>
        </dl>
        <pre class="payload" data-testid="api-payload">GET /api/orders/42</pre>
      </section>
      <p class="note">The probe is visible because this is a teaching fixture. The Playwright spec still reads the response independently and compares it with the customer-facing rendered total.</p>
    </main>
    <script>
      fetch('/api/orders/42')
        .then((response) => response.json())
        .then((order) => {
          document.querySelector('[data-testid="api-total"]').textContent = '$' + order.total.toFixed(2);
          document.querySelector('[data-testid="api-payload"]').textContent = 'GET /api/orders/42\\n' + JSON.stringify(order, null, 2);
          document.querySelector('[data-testid="order-total"]').textContent = '$${DISPLAY_TOTAL.toFixed(2)}';
          document.body.dataset.integrityState = Math.abs(order.total - ${DISPLAY_TOTAL}) < 0.001 ? 'match' : 'mismatch';
        });
    </script>
  </body>
</html>`;

const server = http.createServer((req, res) => {
  if (req.url === '/api/orders/42') {
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ id: 42, total: API_TOTAL }));
    return;
  }
  if (req.url === '/orders/42') {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    res.end(page);
    return;
  }
  res.writeHead(404, { 'content-type': 'text/plain' });
  res.end('not found');
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`mock order app listening at http://127.0.0.1:${PORT}`);
});
