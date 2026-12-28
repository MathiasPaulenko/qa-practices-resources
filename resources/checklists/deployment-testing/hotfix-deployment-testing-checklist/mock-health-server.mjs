import http from 'node:http';

const port = Number(process.argv[2] || 4174);
const mode = process.argv[3] || 'pass';

const bodies = {
  pass: { version: '1.2.4-hotfix', status: 'ok' },
  'wrong-version': { version: '1.2.3', status: 'ok' },
  'missing-version': { status: 'ok' },
  slow: { version: '1.2.4-hotfix', status: 'ok' },
};

const server = http.createServer((req, res) => {
  if (req.url !== '/health') {
    res.writeHead(404, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ error: 'not found' }));
    return;
  }

  const respond = () => {
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify(bodies[mode] || bodies.pass));
  };

  if (mode === 'slow') {
    setTimeout(respond, 150);
    return;
  }

  respond();
});

server.listen(port, '127.0.0.1', () => {
  console.log(`mock hotfix health server listening on ${port} in ${mode} mode`);
});
