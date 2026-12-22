# Plantilla de Baseline de Regresión Visual — Companion

Worksheet en blanco, `backstop.json` listo para producción y un ejemplo completado para definir y aprobar baselines de regresión visual.

## Archivos

| Archivo | Descripción |
|---|---|
| `visual-regression-baseline-template.md` | Worksheet en blanco: config de herramienta, matriz de baselines, viewports, umbrales, regiones ignoradas, flujo de aprobación, mantenimiento |
| `backstop.json` | Config de BackstopJS lista para adaptar, con 3 viewports, selectores ignorados y `readyEvent` |
| `sample-visual-regression-baseline.md` | Ejemplo completado para un sitio de documentación, con registro de decisiones y sign-off |

## Uso

1. Copia `visual-regression-baseline-template.md` a la herramienta de documentación del equipo y completa todas las tablas.
2. Coloca `backstop.json` en la raíz del repo y ajusta `url`, `selectors` e `ignoreSelectors` por página.
3. Conecta el flujo de aprobación al CI para que los diffs bloqueen el merge hasta su revisión.
4. Mantén las regiones ignoradas estrechas — un selector por elemento, nunca un contenedor completo.

## Página de origen

<https://qapractices.com/es/templates/visual-regression-baseline-template/>
