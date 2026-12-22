# Testing de Arquitecturas Zero Trust — Companion

Versiones ejecutables de los snippets de la [Guía de Testing de Arquitecturas Zero Trust](https://qapractices.com/es/documentation/zero-trust-architecture-testing-guide/) de QAPractices.

Todos los specs corren offline: Playwright intercepta cada request y aplica la política Zero Trust localmente, así que no hace falta un IdP, firewall o clúster real. Las aserciones modelan lo que los caminos de deny deben hacer — portálos a tu motor de políticas de staging cuando tengas uno.

## Qué contiene

| Archivo | Qué cubre |
|---|---|
| `tests/privilege-escalation.spec.ts` | Token de usuario estándar recibe `403` en endpoints de admin; claim `role` falsificado es rechazado |
| `tests/segmentation.spec.ts` | Deny este-oeste: un workload del segmento A no alcanza el segmento B; el flujo permitido sigue pasando |
| `tests/posture-check.spec.ts` | Dispositivos no enrolados o sin parchear son denegados aun con credenciales válidas |
| `tests/break-glass.spec.ts` | El camino de emergencia funciona, alerta al usarse y el permiso expira solo |

## Ejecutar

```bash
npm install
npx playwright test
```

Sin configuración de entorno — el motor de políticas mock vive dentro de los specs.
