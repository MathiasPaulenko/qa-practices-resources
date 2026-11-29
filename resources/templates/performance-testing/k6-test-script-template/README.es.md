# Plantilla de Script k6: Aserciones — Companion

Companion ejecutable de https://qapractices.com/es/templates/k6-test-script-template/

## Archivos

- `assertions-template.js` — esqueleto de script reutilizable: bloques `check()`, `expect()`, thresholds como aserciones y métricas custom (Rate/Trend/Counter)
- `checkout-assertions.js` — ejemplo rellenado: baseline de la API de checkout con thresholds por endpoint y aserciones de métricas de negocio

## Ejecución

```bash
# Pase de sanidad con un usuario — demuestra que las aserciones compilan
k6 run --vus 1 --iterations 1 --env BASE_URL=https://tu-staging-url \
       --env TEST_USER=loadtest --env TEST_PASS=secreto assertions-template.js

# Ejecución real — los thresholds deciden el código de salida
k6 run --env BASE_URL=https://tu-staging-url \
       --env TEST_USER=loadtest --env TEST_PASS=secreto checkout-assertions.js
```

Un `check()` fallido no hace fallar la ejecución — los thresholds de `checks` y de métricas custom en `options.thresholds` son los que devuelven código distinto de cero en CI.

Requiere k6 ≥ 1.0 (la plantilla importa `expect` del jslib k6-testing).
