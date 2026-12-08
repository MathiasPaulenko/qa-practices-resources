# Pruebas de APIs de Redes Sociales — Companion

Versiones ejecutables de los snippets de la [Guía de Pruebas de APIs de Redes Sociales](https://qapractices.com/es/documentation/social-media-api/) en QAPractices.

Los tests corren completamente offline: Playwright intercepta las llamadas a la plataforma, así que no hacen falta credenciales reales de Meta/X/LinkedIn. Define `META_APP_SECRET` solo si quieres ejercitar la verificación de firma con un secret real — el secret de prueba por defecto funciona igual.

## Contenido

| Archivo | Qué cubre |
|---|---|
| `tests/rate-limit.spec.ts` | El cliente retrocede ante `429` + `Retry-After` en vez de martillear |
| `tests/webhook-signature.spec.ts` | Verificación HMAC de `X-Hub-Signature-256` — válida, alterada, secret incorrecto |
| `tests/webhook-handshake.spec.ts` | El challenge `GET` de suscripción de Meta devuelve `hub.challenge` |
| `tests/pagination.spec.ts` | La paginación por cursor recorre `paging.next` hasta agotarse |

## Ejecutar

```bash
npm install
npx playwright test
```

`META_APP_SECRET=test-secret` ya es el fallback en los specs — no hace falta configurar entorno para correr en local.
