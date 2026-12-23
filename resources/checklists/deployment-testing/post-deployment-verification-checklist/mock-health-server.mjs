import http from 'node:http';

const port = Number(process.argv[2] || 4173);
const mode = process.argv[3] || 'healthy';

const body = {
  status: mode === 'degraded' ? 'degraded' : 'healthy',
  database: 'up',
  cache: mode === 'healthy' ? 'up' : 'down',
  version: '2026.12.23-demo',
};

const server = http.createServer((req, res) => {
  if (req.url !== '/health') {
    res.writeHead(404, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ error: 'not found' }));
    return;
  }

  res.writeHead(200, { 'content-type': 'application/json' });
  res.end(JSON.stringify(body));
});

server.listen(port, '127.0.0.1', () => {
  console.log(`mock health server listening on ${port} in ${mode} mode`);
});
