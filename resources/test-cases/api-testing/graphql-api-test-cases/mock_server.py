"""Small GraphQL-over-HTTP mock for the GraphQL API test cases companion.

The server is intentionally explicit rather than a GraphQL implementation: it
models the contract decisions used by the article (depth rejection, partial
field authorization, validation errors and subscription events) so the pytest
examples can run locally. State is in memory.

Run manually with: python mock_server.py [port]
"""
import asyncio
import json
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

READ_TOKEN = 'read-token'
WRITE_TOKEN = 'write-token'
SCHEMA_TOKEN = 'schema-token'
MAX_DEPTH = 3

USERS = {}
NEXT_ID = [1025]
SUBSCRIPTIONS = set()
WS_LOOP = None


def gql_error(code, message, path=None):
    error = {'message': message, 'extensions': {'code': code}}
    if path is not None:
        error['path'] = path
    return error


def user_view(user, fields=None, include_email=True):
    fields = fields or ['id', 'email', 'role', 'displayName', 'version']
    view = {}
    for field in fields:
        if field == 'email' and not include_email:
            view[field] = None
        elif field in user:
            view[field] = user[field]
    return view


def reset():
    USERS.clear()
    USERS['usr_1024'] = {
        'id': 'usr_1024',
        'email': 'ada.graphql@test.invalid',
        'role': 'USER',
        'displayName': 'Ada Lovelace',
        'version': 1,
    }
    USERS['usr_2048'] = {
        'id': 'usr_2048',
        'email': 'grace.graphql@test.invalid',
        'role': 'ADMIN',
        'displayName': 'Grace Hopper',
        'version': 1,
    }
    NEXT_ID[0] = 1025


def create_user(input_data):
    uid = f'usr_{NEXT_ID[0]:04d}'
    NEXT_ID[0] += 1
    user = {
        'id': uid,
        'email': input_data['email'],
        'role': input_data.get('role', 'USER'),
        'displayName': input_data.get('displayName') or input_data['email'].split('@')[0],
        'version': 1,
    }
    USERS[uid] = user
    return user


def publish_user_updated(user):
    if WS_LOOP is None:
        return

    async def broadcast():
        stale = []
        for websocket, operation_id in list(SUBSCRIPTIONS):
            message = json.dumps({
                'id': operation_id,
                'type': 'next',
                'payload': {'data': {'userUpdated': user_view(user)}},
            })
            try:
                await websocket.send(message)
            except Exception:
                stale.append((websocket, operation_id))
        for item in stale:
            SUBSCRIPTIONS.discard(item)

    WS_LOOP.call_soon_threadsafe(lambda: asyncio.ensure_future(broadcast()))


def parse_user_fields(query):
    match = re.search(r'user\s*\([^)]*\)\s*\{([^{}]*)\}', query, re.DOTALL)
    if not match:
        return ['id', 'email', 'role', 'displayName', 'version']
    fields = []
    for token in re.split(r'[\s,]+', match.group(1).strip()):
        if token and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', token):
            fields.append(token)
    return fields or ['id']


def handle_user_query(query, variables, auth):
    if query.count('friends') > MAX_DEPTH:
        return {
            'data': {'user': None},
            'errors': [gql_error(
                'QUERY_DEPTH_LIMIT',
                f'Query exceeds maximum depth of {MAX_DEPTH}',
                path=['user'],
            )],
        }

    user_id = variables.get('id')
    if user_id is None:
        return {
            'data': {'user': None},
            'errors': [gql_error('BAD_USER_INPUT', 'Variable "$id" of required type "ID!" was not provided')],
        }
    if not isinstance(user_id, str):
        return {
            'data': {'user': None},
            'errors': [gql_error('BAD_USER_INPUT', 'Variable "$id" must be a string ID')],
        }

    user = USERS.get(user_id)
    if user is None:
        return {'data': {'user': None}}

    fields = parse_user_fields(query)
    can_read_email = auth == WRITE_TOKEN
    view = user_view(user, fields, include_email=can_read_email)
    response = {'data': {'user': view}}
    if 'email' in fields and not can_read_email:
        response['errors'] = [gql_error(
            'FORBIDDEN',
            'Not authorized to read User.email',
            path=['user', 'email'],
        )]
    return response


def handle_aliases(query):
    result = {}
    aliases = re.findall(r'(first|second)\s*:\s*user\s*\(\s*id\s*:\s*"([^"]+)"', query)
    for alias, user_id in aliases:
        user = USERS.get(user_id)
        result[alias] = user_view(user, ['id', 'displayName']) if user else None
    return {'data': result}


def handle_create(variables):
    input_data = variables.get('input') or {}
    email = input_data.get('email')
    if email is None:
        return {'errors': [gql_error(
            'BAD_USER_INPUT',
            'Field "CreateUserInput.email" of required type "String!" was not provided.',
        )]}
    if '@' not in email:
        return {'errors': [gql_error('BAD_USER_INPUT', 'CreateUserInput.email is not a valid email')]}
    if any(user['email'] == email for user in USERS.values()):
        return {'errors': [gql_error('CONFLICT', 'A user with this email already exists')]}
    return {'data': {'createUser': user_view(create_user(input_data))}}


def handle_update(variables):
    uid = str(variables.get('id') or 'usr_1024')
    user = USERS.get(uid)
    if user is None:
        return {'data': {'updateUser': None}, 'errors': [gql_error('NOT_FOUND', f'User {uid} not found')]}
    for key, value in (variables.get('input') or {}).items():
        if key in ('email', 'role', 'displayName'):
            user[key] = value
    user['version'] += 1
    publish_user_updated(user)
    return {'data': {'updateUser': user_view(user)}}


def handle_delete(variables, auth):
    if auth is None:
        return {'errors': [gql_error('UNAUTHENTICATED', 'Authentication required')]}
    if auth != WRITE_TOKEN:
        return {'errors': [gql_error('FORBIDDEN', 'Token scope is read-only')]}
    uid = str(variables.get('id'))
    if uid not in USERS:
        return {'data': {'deleteUser': None}, 'errors': [gql_error('NOT_FOUND', f'User {uid} not found')]}
    del USERS[uid]
    return {'data': {'deleteUser': {'success': True}}}


def handle_introspection(auth):
    if auth != SCHEMA_TOKEN:
        return {'errors': [gql_error('FORBIDDEN', 'Schema introspection is disabled for this identity')]}
    return {'data': {'__schema': {'types': [{'name': 'User'}, {'name': 'Query'}, {'name': 'Mutation'}]}}}


def dispatch(body, auth):
    query = body.get('query') or ''
    variables = body.get('variables') or {}

    if not query and body.get('extensions', {}).get('persistedQuery'):
        return {'errors': [gql_error('PERSISTED_QUERY_NOT_FOUND', 'Persisted query hash is not registered')]}
    if '__schema' in query:
        return handle_introspection(auth)
    if re.search(r'(first|second)\s*:\s*user', query):
        return handle_aliases(query)
    if 'createUser' in query:
        if auth != WRITE_TOKEN:
            return {'errors': [gql_error('FORBIDDEN', 'Token scope is read-only')]}
        return handle_create(variables)
    if 'updateUser' in query:
        if auth != WRITE_TOKEN:
            return {'errors': [gql_error('FORBIDDEN', 'Token scope is read-only')]}
        if not variables.get('input'):
            inline_name = re.search(r'displayName\s*:\s*"([^"]+)"', query)
            if inline_name:
                variables['input'] = {'displayName': inline_name.group(1)}
        return handle_update(variables)
    if 'deleteUser' in query:
        return handle_delete(variables, auth)
    if 'user' in query:
        return handle_user_query(query, variables, auth)
    return {'errors': [gql_error('BAD_REQUEST', 'Unknown operation')]}


async def websocket_handler(websocket):
    try:
        async for raw in websocket:
            try:
                message = json.loads(raw)
            except json.JSONDecodeError:
                continue
            message_type = message.get('type')
            if message_type == 'connection_init':
                await websocket.send(json.dumps({'type': 'connection_ack'}))
            elif message_type == 'subscribe':
                SUBSCRIPTIONS.add((websocket, message.get('id', 'sub-1')))
            elif message_type == 'complete':
                SUBSCRIPTIONS.discard((websocket, message.get('id', 'sub-1')))
    finally:
        for item in list(SUBSCRIPTIONS):
            if item[0] is websocket:
                SUBSCRIPTIONS.discard(item)


def run_ws(port=4001):
    """Start the graphql-transport-ws endpoint on a background event loop."""
    global WS_LOOP
    from websockets.asyncio.server import serve

    loop = asyncio.new_event_loop()
    WS_LOOP = loop

    async def start():
        return await serve(
            websocket_handler,
            '127.0.0.1',
            port,
            subprotocols=['graphql-transport-ws'],
        )

    server = loop.run_until_complete(start())
    threading.Thread(target=loop.run_forever, daemon=True).start()
    return server, loop


class GraphQLHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/graphql':
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get('Content-Length') or 0)
        try:
            body = json.loads(self.rfile.read(length) or b'{}')
        except json.JSONDecodeError:
            payload = {'errors': [gql_error('BAD_REQUEST', 'Request body is not valid JSON')]}
        else:
            auth = self.headers.get('Authorization')
            auth = auth.removeprefix('Bearer ').strip() if auth else None
            payload = dispatch(body, auth)

        data = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def run(port=4000):
    reset()
    return ThreadingHTTPServer(('127.0.0.1', port), GraphQLHandler)


if __name__ == '__main__':
    selected_port = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
    print(f'Mock GraphQL server on http://127.0.0.1:{selected_port}/graphql')
    run(selected_port).serve_forever()
