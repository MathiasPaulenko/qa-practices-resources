# Cheat Sheet de SQL Queries para Testing — Companion

Todos los bloques de queries del [Cheat Sheet de SQL Queries para Testing](https://qapractices.com/es/documentation/sql-queries-for-testing-cheat-sheet/) en QAPractices.com, organizados como archivos `.sql` ejecutables que puedes apuntar a una base de datos de test o adaptar al paso de verificación de tu suite.

## Archivos

| Archivo | Qué cubre |
| --- | --- |
| `core-commands.sql` | SELECT básico, cláusulas WHERE, JOINs, agregación, subqueries y CRUD — la referencia de comandos de todos los días. |
| `testing-patterns.sql` | Los bloques específicos de QA: verificar datos después de llamadas de API, integridad referencial, chequeos de consistencia y limpieza de datos de test. |
| `useful-functions.sql` | Funciones de string, fecha y condicionales, con notas de dialecto MySQL/PostgreSQL en los comentarios. |

## Requisitos

- Cualquier base de datos relacional. Los ejemplos asumen un esquema `users`/`orders`/`products`/`order_items`.
- Las notas de dialecto están en los comentarios: `AUTO_INCREMENT` e `INSTR` son de MySQL; `INTERVAL '24 hours'` y `EXPLAIN ANALYZE` son de PostgreSQL. En SQL Server usa `TOP` en vez de `LIMIT` y `GETDATE()` en vez de `NOW()`.

## Uso

```bash
# Correr un archivo completo contra una base de test (PostgreSQL)
psql -d test_db -f testing-patterns.sql

# O MySQL
mysql -D test_db < testing-patterns.sql
```

Corre las queries de verificación dentro de una transacción con rollback, o contra una réplica de lectura — nunca contra producción. Marca las filas de test con un patrón reconocible (p. ej. `email LIKE '%+qa%@%'`) para que el teardown sea seguro.
