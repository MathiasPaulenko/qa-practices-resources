import sys
import threading
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mock_server import reset, run, run_ws  # noqa: E402

READ_AUTH = {'Authorization': 'Bearer read-token'}
WRITE_AUTH = {'Authorization': 'Bearer write-token'}
SCHEMA_AUTH = {'Authorization': 'Bearer schema-token'}


def graphql(base_url, query, variables=None, headers=None):
    merged = {'Content-Type': 'application/json'}
    merged.update(headers or {})
    response = requests.post(
        f'{base_url}/graphql',
        json={'query': query, 'variables': variables or {}},
        headers=merged,
        timeout=5,
    )
    assert response.status_code == 200
    return response.json()


@pytest.fixture(scope='session')
def base_url():
    server = run(port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{port}'
    server.shutdown()
    server.server_close()


@pytest.fixture(scope='session')
def ws_url():
    pytest.importorskip('websockets')
    server, loop = run_ws(port=0)
    port = server.sockets[0].getsockname()[1]
    yield f'ws://127.0.0.1:{port}'
    loop.call_soon_threadsafe(server.close)
    loop.call_soon_threadsafe(loop.stop)


@pytest.fixture(autouse=True)
def clean_state():
    reset()
