# GraphQL API Test Cases — Runnable Companion

> Runnable companion for [GraphQL API Test Cases](https://qapractices.com/test-cases/graphql-api-test-cases/).

A stdlib-only mock GraphQL endpoint plus a pytest 8.3 suite for the highest-risk examples in the article: field selection, variable validation, query-depth rejection, aliases, introspection policy, partial field authorization, mutation read-back, mutation input validation, write authorization and mutation-triggered subscription events.

The mock is deliberately small. It is not a GraphQL server implementation; it models the contract decisions in the article so the test assertions can run without external services.

## Files

- `mock_server.py` — in-memory GraphQL-over-HTTP mock on `POST /graphql`, with a `graphql-transport-ws` subscription endpoint when started through the test fixture.
- `tests/test_queries.py` — query shape, variables, depth, aliases, introspection and field-level authorization.
- `tests/test_mutations.py` — create/read-back, validation errors and read-only versus write-token behavior.
- `tests/test_subscriptions.py` — WebSocket handshake and mutation-triggered `userUpdated` event.
- `requirements.txt` — pinned test dependencies.

## How to use

```bash
python -m pip install -r requirements.txt
python -m pytest tests/ -v
```

The fixtures start the HTTP mock and WebSocket endpoint on ephemeral local ports. You can also run the HTTP mock manually:

```bash
python mock_server.py 4000
```

Then send requests to `http://127.0.0.1:4000/graphql` with one of the demo bearer tokens:

- `read-token` — reads public user fields but not `email`.
- `write-token` — reads and writes user data.
- `schema-token` — allows introspection.

## Requirements

- Python 3.11+
- pytest 8.3.5
- pytest-asyncio 0.24.0
- requests 2.32.5
- websockets 15.0.1
