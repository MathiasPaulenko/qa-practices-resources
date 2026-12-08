# Pruebas de Integridad de Datos — Ejemplos Ejecutables

Companion de la [Guía de Integridad de Datos: Mejores Prácticas](https://qapractices.com/es/documentation/data-integrity/) en QAPractices. Tres ejemplos ejecutables que cubren los patrones centrales de la guía: checks SQL de integridad, un script de validación con Great Expectations 1.x y un spec de Playwright que compara los totales renderizados en la UI contra la respuesta de la API.

## Archivos

| Archivo | Qué hace |
|---|---|
| `integrity_checks.sql` | Seis checks para Postgres — unicidad, integridad referencial, nulidad, invariante del total del pedido, reconciliación origen/destino y validez temporal. Cada uno devuelve cero filas con datos sanos. |
| `gx_expectations.py` | Script de Great Expectations 1.x (probado en 1.25.0) que valida una tabla `orders` de Postgres usando `context.data_sources` y `batch.validate`. |
| `order-total.spec.ts` | Spec de Playwright que verifica que el elemento `[data-testid="order-total"]` coincide con `order.total` de la respuesta de la API. |

## Requisitos

- PostgreSQL 15+ (los checks SQL y el script de GX asumen un esquema `orders`/`order_items`/`customers`/`customer_addresses`)
- Python 3.11+ con `great-expectations>=1.0`
- Node 20+ con `@playwright/test` para el spec

## Uso

```bash
# SQL: ejecuta contra tu instancia de Postgres
psql "$DATABASE_URL" -f integrity_checks.sql

# Python: apunta GX al warehouse y valida la tabla orders
export GX_CONNECTION_STRING="postgresql+psycopg2://user:password@localhost:5432/warehouse"
python gx_expectations.py   # sale con 0 si todo pasa, 1 si alguna expectativa falla

# Playwright: sirve la app bajo prueba y después
npx playwright test order-total.spec.ts
```

El script de GX termina con código de error cuando alguna expectativa falla, así que puede bloquear un paso del pipeline directamente.
