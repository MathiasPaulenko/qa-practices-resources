import http from 'node:http';

const port = Number(process.env.PRACTICE_API_PORT || process.env.PORT || 4020);
const mode = process.env.PRACTICE_API_MODE || 'fixed';
const token = 'qatoken-admin-001';
const responseDelayMs = 15;

const seedUsers = [
  { id: 1, name: 'Ada Lovelace', email: 'admin@qapractices.test', role: 'admin' },
  { id: 2, name: 'Grace Hopper', email: 'grace@qapractices.test', role: 'member' },
];

let users = [];
let nextId = 3;

function resetUsers() {
  users = seedUsers.map((user) => ({ ...user }));
  nextId = 3;
}

resetUsers();

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload);
  setTimeout(() => {
    res.writeHead(status, {
      'content-type': 'application/json; charset=utf-8',
      'content-length': Buffer.byteLength(body),
    });
    res.end(body);
  }, responseDelayMs);
}

function sendNoContent(res, status) {
  setTimeout(() => {
    res.writeHead(status);
    res.end();
  }, responseDelayMs);
}

function sendError(res, status, code, message, fields) {
  const error = { code, message };
  if (fields) error.fields = fields;
  sendJson(res, status, { error });
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 100_000) {
        reject(Object.assign(new Error('payload too large'), { statusCode: 413 }));
        req.destroy();
      }
    });
    req.on('end', () => {
      if (!raw) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(raw));
      } catch {
        reject(Object.assign(new Error('malformed json'), { statusCode: 400 }));
      }
    });
    req.on('error', reject);
  });
}

function requireAuth(req, res) {
  if (req.headers.authorization !== `Bearer ${token}`) {
    sendError(res, 401, 'UNAUTHORIZED', 'A valid bearer token is required.');
    return false;
  }
  return true;
}

function validateUserPayload(payload) {
  const missing = [];
  for (const field of ['name', 'email', 'role']) {
    if (typeof payload[field] !== 'string' || payload[field].trim() === '') {
      missing.push(field);
    }
  }

  if (missing.length > 0) {
    return {
      status: 400,
      code: 'VALIDATION_ERROR',
      message: 'name, email and role are required non-empty strings.',
      fields: missing,
    };
  }

  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(payload.email)) {
    return {
      status: 422,
      code: 'INVALID_EMAIL',
      message: 'email must contain a valid address.',
      fields: ['email'],
    };
  }

  if (!['admin', 'member', 'viewer'].includes(payload.role)) {
    return {
      status: 422,
      code: 'INVALID_ROLE',
      message: 'role must be admin, member or viewer.',
      fields: ['role'],
    };
  }

  return null;
}

function findUser(id) {
  return users.find((user) => user.id === id);
}

function emailBelongsToAnotherUser(email, id) {
  return users.some((user) => user.email === email && user.id !== id);
}

async function handleRequest(req, res) {
  const url = new URL(req.url, `http://${req.headers.host || '127.0.0.1'}`);
  const path = url.pathname.replace(/\/+$/, '') || '/';
  const method = req.method || 'GET';

  if (method === 'GET' && path === '/health') {
    sendJson(res, 200, { status: 'ok', service: 'postman-practice-api', mode });
    return;
  }

  if (method === 'POST' && path === '/__reset') {
    resetUsers();
    sendJson(res, 200, { status: 'reset', users: users.length });
    return;
  }

  if (method === 'POST' && path === '/login') {
    const body = await readJsonBody(req);
    if (body.email !== 'admin@qapractices.test' || body.password !== 'secure-password-123') {
      sendError(res, 401, 'INVALID_CREDENTIALS', 'Email or password is incorrect.');
      return;
    }

    sendJson(res, 200, {
      token,
      tokenType: 'Bearer',
      user: findUser(1),
    });
    return;
  }

  const userMatch = path.match(/^\/users(?:\/(\d+))?$/);
  if (userMatch) {
    if (!requireAuth(req, res)) return;

    const id = userMatch[1] ? Number(userMatch[1]) : null;

    if (method === 'GET' && id !== null) {
      const user = findUser(id);
      if (!user) {
        sendError(res, 404, 'USER_NOT_FOUND', `User ${id} was not found.`);
        return;
      }
      sendJson(res, 200, user);
      return;
    }

    if (method === 'POST' && id === null) {
      const body = await readJsonBody(req);
      const validationError = mode === 'broken-validation' ? null : validateUserPayload(body);
      if (validationError) {
        sendError(res, validationError.status, validationError.code, validationError.message, validationError.fields);
        return;
      }

      if (emailBelongsToAnotherUser(body.email, -1)) {
        sendError(res, 409, 'DUPLICATE_EMAIL', 'A user with this email already exists.', ['email']);
        return;
      }

      const user = {
        id: nextId,
        name: body.name,
        email: body.email,
        role: body.role,
      };
      nextId += 1;
      if (mode !== 'broken-persistence') {
        users.push(user);
      }
      sendJson(res, 201, user);
      return;
    }

    if (method === 'PUT' && id !== null) {
      const existing = findUser(id);
      if (!existing) {
        sendError(res, 404, 'USER_NOT_FOUND', `User ${id} was not found.`);
        return;
      }

      const body = await readJsonBody(req);
      const validationError = validateUserPayload(body);
      if (validationError) {
        sendError(res, validationError.status, validationError.code, validationError.message, validationError.fields);
        return;
      }

      if (emailBelongsToAnotherUser(body.email, id)) {
        sendError(res, 409, 'DUPLICATE_EMAIL', 'A user with this email already exists.', ['email']);
        return;
      }

      Object.assign(existing, {
        name: body.name,
        email: body.email,
        role: body.role,
      });
      sendJson(res, 200, existing);
      return;
    }

    if (method === 'DELETE' && id !== null) {
      const index = users.findIndex((user) => user.id === id);
      if (index === -1) {
        sendError(res, 404, 'USER_NOT_FOUND', `User ${id} was not found.`);
        return;
      }
      users.splice(index, 1);
      sendNoContent(res, 204);
      return;
    }
  }

  sendError(res, 404, 'ROUTE_NOT_FOUND', `No route matches ${method} ${path}.`);
}

const server = http.createServer((req, res) => {
  handleRequest(req, res).catch((error) => {
    if (error.statusCode === 400) {
      sendError(res, 400, 'MALFORMED_JSON', 'Request body must be valid JSON.');
      return;
    }
    if (error.statusCode === 413) {
      sendError(res, 413, 'PAYLOAD_TOO_LARGE', 'Request body must stay below 100 KB.');
      return;
    }
    console.error(error);
    sendError(res, 500, 'INTERNAL_ERROR', 'Unexpected practice API failure.');
  });
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Practice API listening on http://127.0.0.1:${port} (${mode})`);
});
