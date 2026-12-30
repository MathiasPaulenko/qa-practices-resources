# Checklist de seguridad API — Companion

Harness ejecutable de puerta de release para la [Checklist de seguridad API con pruebas OWASP ejecutables](https://qapractices.com/es/checklists/api-security-testing-checklist-owasp).

## Qué es

Un laboratorio Node.js sin dependencias externas con dos modos deterministas:

- `vulnerable` — la misma API con diez fallos intencionados en autorización de objetos, autenticación, mass assignment, rate limiting, autorización de funciones, SSRF, manejo de errores, inventario y verificación de webhooks.
- `fixed` — las mismas rutas con los controles de la puerta de release activados.

`src/probe.mjs` ejecuta diez sondas de caja negra contra los dos modos. La corrida canónica falla 0/10 comprobaciones de control seguro en modo `vulnerable` y pasa 10/10 en modo `fixed`. Ese contraste es la evidencia que cita la página: el mismo conjunto de sondas discrimina la build vulnerable de la corregida en lugar de limitarse a ilustrar los conceptos.

## Archivos

| Archivo | Contenido |
|---|---|
| `src/harness.mjs` | API local, fixtures de tokens tipo JWT, diez sondas y utilidades para escribir el CSV |
| `src/probe.mjs` | Ejecuta las sondas contra los modos vulnerable y fixed, y emite el informe canónico |
| `src/write-csv.mjs` | Genera los CSV importables en inglés y español desde las fuentes JSON |
| `data/checks.json` / `data/checks.es.json` | Treinta filas de puerta de release que cubren OWASP API1-API10, en inglés y español |
| `csv/api-security-testing-checklist-owasp.csv` / `.es.csv` | CSV generados con ids estables y columnas para importar en herramientas |
| `evidence/probe-output.txt` | Salida versionada de la corrida canónica de sondas |
| `test/harness.test.mjs` | Suite de tests de Node para el comportamiento fixed/vulnerable y el formato CSV |

## Uso

Necesita Node.js 20 o superior. No hace falta instalar dependencias.

```bash
npm test
npm run probe
npm run generate:csv
```

`npm test` levanta el laboratorio en un puerto local efímero y verifica directamente el comportamiento de seguridad. `npm run probe` imprime el informe de los dos modos. `npm run generate:csv` reescribe los dos archivos CSV desde las fuentes JSON; permanecen estables salvo que cambien las filas de la checklist.

## Cobertura de las sondas

| Sonda | Expectativa segura |
|---|---|
| API1-01/API1-02 | User B no puede leer ni escribir el objeto de User A |
| API2-01 | Los tokens expirados y manipulados devuelven 401 |
| API3-01 | El `role` enviado por mass assignment se ignora y los campos sensibles no aparecen en la respuesta |
| API4-01 | La sexta request rápida devuelve 429 con `Retry-After: 2` |
| API5-01 | Un usuario regular no puede llamar la ruta admin |
| API7-01 | Una URL de metadata en loopback se bloquea antes del fetch |
| API8-01 | JSON malformado devuelve un 400 estable sin internals del parser |
| API9-01 | El endpoint v0 no documentado está retirado |
| API10-02 | Una firma de webhook inválida devuelve 401 |

## Casos discriminables para verificación

El harness está construido para fallar cuando el control falla:

1. Autorización por propietario: quitar el chequeo `order.ownerId !== auth.userId` hace fallar API1-01/API1-02 en modo fixed.
2. Verificación JWT: ignorar la firma o la expiración hace fallar API2-01 en modo fixed.
3. Rate limiting: subir el umbral o quitar `Retry-After` hace fallar API4-01 exactamente en la sonda de burst.
4. Verificación de webhooks: aceptar un HMAC inválido hace fallar API10-02.
5. Control de inventario: restaurar `/v0/users` hace fallar API9-01 aunque `/v1/openapi.json` siga sin listarlo.

## Evidencia canónica

`evidence/probe-output.txt` es el registro canónico citado por el sitio. Reproducir la corrida escribe en stdout; ese archivo solo se actualiza deliberadamente cuando cambian el harness o el comportamiento esperado.

El laboratorio local prueba la lógica de las sondas y las formas de respuesta esperadas. No sustituye la evidencia de staging: usa las filas del CSV para archivar endpoint real, usuarios, request ids, diffs de rutas y referencias de configuración de tu propio sistema.

Recurso del sitio: [qapractices.com/es/checklists/api-security-testing-checklist-owasp](https://qapractices.com/es/checklists/api-security-testing-checklist-owasp)
