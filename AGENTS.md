# QA Practices Resources — Guía del agente

Repo companion de [qa-practices-web](https://github.com/MathiasPaulenko/qa-practices-web): ejemplos ejecutables, laboratorios y evidencia reproducible enlazados desde los recursos del sitio.

## Regla de higiene de trabajo

Todo el trabajo permanece dentro de las carpetas del proyecto: este repo o `D:\Proyectos\codigo\qa-practices-web\`. Nada de ficheros temporales, clones, venvs ni salidas en `%TEMP%`, `/tmp`, `C:\Temp` ni otras ubicaciones. El trabajo desechable (clones de reader tests, venvs, probes) vive en `scratch/` del repo web — ver la regla 7 del `AGENTS.md` de qa-practices-web, que es el documento maestro del programa.

## Estructura

- `resources/{type}/{topic}/{slug}/` — un directorio por companion, con `meta.json`, `README.md`, `README.es.md` y los archivos del ejemplo.
- Tras añadir o tocar un companion, `npm run build` regenera `resources.json`.
- La evidencia versionada (`evidence/`, `results/`) es canónica: las reproducciones escriben en el directorio de corrida que cada README indique, nunca la pisan salvo mantenimiento explícito.

## Flujo de commits

Commits atómicos con Conventional Commits, en inglés. Commit y push solo cuando el usuario lo pida explícitamente.
