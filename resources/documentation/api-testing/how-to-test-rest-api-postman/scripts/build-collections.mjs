import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const examplesDir = path.join(root, 'examples');
const collectionsDir = path.join(root, 'collections');

function readExample(file) {
  return fs.readFileSync(path.join(examplesDir, file), 'utf8').replace(/\r\n/g, '\n').replace(/\n$/, '');
}

function scriptEvent(file, listen = 'test') {
  return {
    listen,
    script: {
      type: 'text/javascript',
      exec: readExample(file).split('\n'),
    },
  };
}

function inlineTest(lines) {
  return {
    listen: 'test',
    script: {
      type: 'text/javascript',
      exec: lines,
    },
  };
}

function url(pathSegments) {
  return {
    raw: `{{baseUrl}}/${pathSegments.join('/')}`,
    host: ['{{baseUrl}}'],
    path: pathSegments,
  };
}

function jsonBody(value) {
  return {
    mode: 'raw',
    raw: JSON.stringify(value, null, 2),
    options: { raw: { language: 'json' } },
  };
}

function headers(entries) {
  return entries.map(([key, value]) => ({ key, value, type: 'text' }));
}

function item({ name, method, pathSegments, body, testFile, preRequestFile, headerEntries = [], description }) {
  const events = [];
  if (preRequestFile) events.push(scriptEvent(preRequestFile, 'prerequest'));
  if (testFile) events.push(scriptEvent(testFile));

  const request = {
    method,
    header: headerEntries,
    url: url(pathSegments),
  };
  if (body) request.body = jsonBody(body);
  if (description) request.description = description;

  return {
    name,
    request,
    event: events,
  };
}

const jsonHeader = ['Content-Type', 'application/json'];
const bearer = ['Authorization', 'Bearer {{authToken}}'];

function buildSmokeCollection() {
  return {
    info: {
      name: 'JSONPlaceholder Smoke and Limits',
      description: 'Read-only smoke checks plus executable proof of what JSONPlaceholder does not validate or persist.',
      schema: 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
    },
    item: [
      {
        name: 'JSONPlaceholder truth serum',
        item: [
          item({
            name: 'GET User Shape',
            method: 'GET',
            pathSegments: ['users', '1'],
            testFile: 'assertions-jsonplaceholder-get.js',
          }),
          item({
            name: 'POST Fake Create',
            method: 'POST',
            pathSegments: ['users'],
            headerEntries: headers([jsonHeader]),
            body: { name: 'Jane Doe', email: 'jane@qapractices.test', role: 'admin' },
            testFile: 'jsonplaceholder-create-tests.js',
          }),
          item({
            name: 'GET Created Id Is Missing',
            method: 'GET',
            pathSegments: ['users', '{{jsonPlaceholderCreatedId}}'],
            testFile: 'jsonplaceholder-not-persisted-tests.js',
          }),
          item({
            name: 'POST Invalid Payload Is Accepted',
            method: 'POST',
            pathSegments: ['users'],
            headerEntries: headers([jsonHeader]),
            body: { name: 'Invalid Email', email: 'invalid-email', role: 'admin' },
            testFile: 'jsonplaceholder-invalid-payload-tests.js',
          }),
          item({
            name: 'POST Login Does Not Exist',
            method: 'POST',
            pathSegments: ['login'],
            headerEntries: headers([jsonHeader]),
            body: { email: 'admin@qapractices.test', password: 'secure-password-123' },
            testFile: 'jsonplaceholder-login-tests.js',
          }),
        ],
      },
    ],
  };
}

function buildLocalCollection() {
  return {
    info: {
      name: 'Postman REST API Practice — Local Deterministic API',
      description: 'Authenticated CRUD, negative validation and data-driven workflow for the qapractices Postman tutorial.',
      schema: 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
    },
    item: [
      {
        name: '00 Setup',
        item: [
          item({
            name: 'POST Reset Practice Data',
            method: 'POST',
            pathSegments: ['__reset'],
            testFile: null,
            description: 'Restores the two seeded users before the workflow.',
          }),
          item({
            name: 'POST Login',
            method: 'POST',
            pathSegments: ['login'],
            headerEntries: headers([jsonHeader]),
            body: { email: '{{adminEmail}}', password: '{{adminPassword}}' },
            testFile: 'login-save-token.js',
          }),
        ],
      },
      {
        name: '01 Authenticated CRUD',
        item: [
          item({
            name: 'GET Current User',
            method: 'GET',
            pathSegments: ['users', '{{userId}}'],
            headerEntries: headers([bearer]),
            testFile: 'local-user-assertions.js',
          }),
          item({
            name: 'POST Create User',
            method: 'POST',
            pathSegments: ['users'],
            headerEntries: headers([jsonHeader, bearer]),
            preRequestFile: 'pre-request-dynamic-user.js',
            body: { name: '{{newUserName}}', email: '{{newUserEmail}}', role: 'viewer' },
            testFile: 'create-user-tests.js',
          }),
          item({
            name: 'GET Created User',
            method: 'GET',
            pathSegments: ['users', '{{createdUserId}}'],
            headerEntries: headers([bearer]),
            testFile: 'created-user-persistence-tests.js',
          }),
          item({
            name: 'DELETE Created User',
            method: 'DELETE',
            pathSegments: ['users', '{{createdUserId}}'],
            headerEntries: headers([bearer]),
            testFile: 'delete-user-tests.js',
          }),
          item({
            name: 'GET Deleted User Returns 404',
            method: 'GET',
            pathSegments: ['users', '{{createdUserId}}'],
            headerEntries: headers([bearer]),
            testFile: 'deleted-user-tests.js',
          }),
        ],
      },
      {
        name: '02 Negative Checks',
        item: [
          item({
            name: 'POST Invalid User Returns 422',
            method: 'POST',
            pathSegments: ['users'],
            headerEntries: headers([jsonHeader, bearer]),
            body: { name: 'Invalid Email', email: 'invalid-email', role: 'member' },
            testFile: 'invalid-user-negative-tests.js',
          }),
          item({
            name: 'GET User Without Token Returns 401',
            method: 'GET',
            pathSegments: ['users', '1'],
            testFile: 'unauthorized-user-tests.js',
          }),
        ],
      },
      {
        name: '03 Data-Driven Validation',
        item: [
          item({
            name: 'POST Login for Data Run',
            method: 'POST',
            pathSegments: ['login'],
            headerEntries: headers([jsonHeader]),
            body: { email: '{{adminEmail}}', password: '{{adminPassword}}' },
            testFile: 'login-save-token.js',
          }),
          item({
            name: 'PUT Update User Validation',
            method: 'PUT',
            pathSegments: ['users', '2'],
            headerEntries: headers([jsonHeader, bearer]),
            preRequestFile: 'data-driven-prepare.js',
            body: { name: '{{ddName}}', email: '{{ddEmail}}', role: '{{ddRole}}' },
            testFile: 'data-driven-validation.js',
          }),
        ],
      },
    ],
  };
}

// The reset request has a tiny inline test because it is operational setup, not a teaching snippet.
const localCollection = buildLocalCollection();
localCollection.item[0].item[0].event.push(inlineTest([
  'pm.test("Practice data reset", function () {',
  '    pm.response.to.have.status(200);',
  '    const body = pm.response.json();',
  '    pm.expect(body.users).to.eql(2);',
  '});',
]));

const outputs = [
  ['jsonplaceholder-smoke.postman_collection.json', buildSmokeCollection()],
  ['local-api-workflow.postman_collection.json', localCollection],
];

for (const [file, collection] of outputs) {
  fs.writeFileSync(path.join(collectionsDir, file), `${JSON.stringify(collection, null, 2)}
`, 'utf8');
  console.log(`built collections/${file}`);
}
