# Casos de prueba de expiración de tokens JWT

Laboratorio complementario de [Casos de prueba de expiración de tokens JWT](https://qapractices.com/es/test-cases/jwt-token-expiration-test-cases/).

Esta fixture es una aplicación Flask determinista. Emite JWT HS256 con issuer, audience, TTL y tolerancia de reloj fijos para que las pruebas de expiración puedan verificar el comportamiento HTTP exacto sin depender de un proveedor de identidad externo.

## Qué cubre

- expiración del token de acceso en `exp` y después de `exp`
- comportamiento límite de `nbf` con una tolerancia de 30 segundos
- rotación de refresh tokens y detección de reuso de un solo uso
- solicitudes de refresh concurrentes
- refresh tokens expirados y desconocidos
- revocación por logout antes de la expiración natural
- gracia de retiro de cinco segundos para tokens de acceso rotados
- solicitudes en curso que empiezan antes de expirar y terminan después
- comportamiento de reintento inmediato cuando se pierde una respuesta de refresh correcta

## Requisitos

- Python 3.11+
- Flask 3.x
- PyJWT 2.x
- pytest 8.3+

Instala las dependencias:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Ejecuta los casos:

```bash
pytest tests/ -q
```

Los nombres de los tests corresponden a los casos `TC-JWT-EXP-*` del artículo. Ejecuta `python app.py` si quieres inspeccionar respuestas con curl o un cliente API; la suite pytest usa el cliente de pruebas de Flask y no necesita un servidor activo.

## Contrato usado por las pruebas

| Elemento | Valor |
|---|---|
| Login | `POST /oauth/token` |
| Refresh | `POST /oauth/refresh` |
| Logout | `POST /logout` |
| API protegida | `GET /api/profile` |
| API protegida lenta | `GET /api/slow-report` |
| TTL del token de acceso | 900 segundos |
| TTL del refresh token | 3600 segundos |
| Tolerancia de reloj aceptada | 30 segundos |
| Ventana de carrera en rotación | 0,5 segundos |
| Gracia del token de acceso retirado | 5 segundos |

El laboratorio usa HS256 solo porque es una fixture local compacta. Lo importante aquí es fijar un algoritmo esperado; los ataques de confusión de claves asimétricas pertenecen al recurso separado de autenticación JWT.
