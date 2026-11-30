# Casos de Prueba de API GraphQL — Companion Ejecutable

> Companion ejecutable para [Casos de Prueba de API GraphQL](https://qapractices.com/es/test-cases/graphql-api-test-cases/).

Un endpoint GraphQL mock escrito solo con stdlib más una suite de pytest 8.3 para los ejemplos de mayor riesgo del artículo: selección de campos, validación de variables, rechazo por profundidad, aliases, política de introspección, autorización parcial de campos, lectura posterior de mutations, validación de entrada, autorización de escritura y eventos de subscription disparados por mutations.

El mock es deliberadamente pequeño. No es una implementación de servidor GraphQL; modela las decisiones de contrato del artículo para que las aserciones de prueba puedan ejecutarse sin servicios externos.

## Archivos

- `mock_server.py` — mock GraphQL-over-HTTP en memoria sobre `POST /graphql`, con endpoint de subscription `graphql-transport-ws` cuando se inicia desde la fixture de pruebas.
- `tests/test_queries.py` — forma de queries, variables, profundidad, aliases, introspección y autorización a nivel de campo.
- `tests/test_mutations.py` — crear/leer después, errores de validación y comportamiento de token de solo lectura frente a escritura.
- `tests/test_subscriptions.py` — handshake WebSocket y evento `userUpdated` disparado por una mutation.
- `requirements.txt` — dependencias de prueba pineadas.

## Cómo usarlo

```bash
python -m pip install -r requirements.txt
python -m pytest tests/ -v
```

Las fixtures inician el mock HTTP y el endpoint WebSocket en puertos locales efímeros. También puedes ejecutar el mock HTTP manualmente:

```bash
python mock_server.py 4000
```

Luego envía peticiones a `http://127.0.0.1:4000/graphql` con uno de los tokens bearer de demo:

- `read-token` — lee campos públicos de usuario pero no `email`.
- `write-token` — lee y escribe datos de usuario.
- `schema-token` — permite introspección.

## Requisitos

- Python 3.11+
- pytest 8.3.5
- pytest-asyncio 0.24.0
- requests 2.32.5
- websockets 15.0.1
