# Companion de evidencia: SonarQube vs Qlty vs ESLint Security

Este es el proyecto ejecutable detrás de la comparativa de QA Practices sobre SonarQube Community Build, Qlty y `eslint-plugin-security`. No es una aplicación segura. El fixture de Express es vulnerable a propósito para medir las tres capas contra el mismo código en lugar de comparar solo páginas de producto.

La evidencia canónica está en `results/`. Las reproducciones escriben en `runs/local/` y no pisan esos archivos.

## Qué contiene el fixture

El fixture es una aplicación pequeña de Node.js 26 con Express 5.2.1 y 147 NCLOC según SonarQube. Incluye:

- una consulta SQL montada con un template string de JavaScript;
- un valor HTTP que cruza rutas, servicio y repositorio antes de llegar a esa consulta;
- interpolación de HTML reflejado sin escape;
- `eval` para fórmulas de informes;
- un nombre de archivo no literal pasado a `fs.readFileSync`;
- un nombre de archivo interpolado en `child_process.exec`;
- una clave de objeto controlada por el usuario que `eslint-plugin-security` marca como object injection;
- un control negativo seguro con `Map.get` para ese mismo caso;
- dos módulos de mantenimiento casi idénticos para medir duplicación;
- una clave API falsa de proveedor de pagos. El valor es inválido a propósito y solo existe para probar la detección de secretos.

## Versiones medidas

| Capa | Versión de la corrida | Papel en este proyecto |
|---|---:|---|
| ESLint | 10.17.0 | Análisis estático local de JavaScript |
| eslint-plugin-security | 4.2.1 | Reglas de seguridad para ESLint |
| Qlty CLI | 0.683.0 | Orquesta ESLint, Semgrep, Gitleaks y detección de duplicación |
| Semgrep mediante Qlty | 1.179.0 | Reglas SAST locales, incluidas las de `.semgrep.yaml` |
| Gitleaks mediante Qlty | 8.29.1 | Detección de secretos |
| SonarQube Community Build | 26.12.0.136340 | Línea base en servidor, métricas de duplicación y quality gates |
| SonarScanner CLI | 8.5.0.16571 | Scanner usado contra el servidor temporal de Community Build |

La evidencia de Sonar usa las imágenes Docker `sonarqube:26.12.0.136340-community` y `sonarsource/sonar-scanner-cli:12.5.0.4351_8.5.0`. El tamaño local sin comprimir reportado por Docker era de unos 2,40 GB para el servidor y 1,44 GB para el scanner.

## Resultados principales

| Evidencia | Resultado |
|---|---|
| Fixture positivo con ESLint | 4 hallazgos, código de salida 1, mediana de 333 ms en tres corridas |
| Control negativo con ESLint | 0 hallazgos, código de salida 0 |
| Qlty check | 7 hallazgos: los 4 de ESLint, 2 reglas Semgrep propias y 1 hallazgo de Gitleaks |
| Qlty smells | 2 hallazgos de duplicación en los módulos de mantenimiento |
| Preparación fría de Qlty | 331.532 ms para el primer `qlty check` con la caché de herramientas vacía |
| Feedback cálido de Qlty | mediana de 1.313 ms en `qlty check` y de 1.180 ms en `qlty smells` |
| Issues de SonarQube Community | 2 vulnerabilidades: `javascript:S1523` por `eval` y `javascript:S5689` por exposición de versión de Express |
| Duplicación en SonarQube | 2 bloques duplicados y 31,4% de líneas duplicadas como medidas, no como issues |
| Tiempo de scan de SonarQube | 20.569 ms con el gate por defecto y 19.008 ms con el gate estricto de vulnerabilidades overall |
| Arranque de SonarQube | 36.648 ms desde un contenedor nuevo hasta estado `UP` |
| Gate Sonar way por defecto | Pasó en el primer scan de línea base aun con las dos vulnerabilidades presentes |
| Gate overall estricto | Falló porque las vulnerabilidades overall eran mayores que cero; el scanner salió con código 3 |

El resultado negativo más importante es deliberado: ninguna de las tres capas reportó el dataflow HTTP→SQL entre archivos en este fixture de Community Build. La regla Semgrep propia de Qlty sí marcó la construcción SQL dinámica visible localmente. SonarQube Community Build tampoco reportó la interpolación HTML reflejada. Es evidencia sobre este fixture y esta edición, no una prueba universal de que esas herramientas nunca detecten defectos parecidos.

## Estructura del repositorio

```text
src/                         fixture Express deliberadamente vulnerable
negative-control/            control seguro basado en Map
scripts/run-eslint.mjs       medición local repetida de ESLint
scripts/run-qlty.mjs         medición Dockerizada de Qlty con caché de herramientas
scripts/run-sonar-community.mjs  servidor SonarQube desechable más scanner
scripts/verify-detection-matrix.mjs  parsea evidencia y construye matrices
scripts/render-evidence-charts.mjs  render determinista en SVG y JSON de la evidencia de tiempos
results/                     evidencia canónica versionada con el companion
runs/local/                  salida generada de reproducción; ignorada por git
.github/workflows/quality.yml  harness de CI para las tres capas
```

## Reproducir las mediciones

Requisitos:

- Node.js 26.x y npm;
- Docker en ejecución;
- espacio suficiente para la caché de herramientas de Qlty y las dos imágenes Docker de Sonar.

Instala las dependencias pineadas:

```bash
npm ci
```

Ejecuta la medición local de ESLint:

```bash
npm run measure:eslint
```

Ejecuta Qlty en Docker:

```bash
npm run measure:qlty
```

La primera corrida de Qlty es lenta porque el CLI descarga Node, Python, ESLint y Semgrep en su caché. Las corridas siguientes reutilizan `runs/local/qlty-cache`. Si quieres medir otra vez el arranque en frío, borra antes ese directorio generado.

Ejecuta SonarQube Community Build en Docker:

```bash
npm run measure:sonar
```

El script crea una red Docker y un servidor temporales, cambia la contraseña inicial de admin dentro de ese servidor desechable, genera un token de scanner, ejecuta scans con gate por defecto y estricto, recoge los payloads de la API y elimina contenedores y red. Ningún token se escribe en el repositorio. Usa `--keep` solo si quieres inspeccionar el servidor mientras sigue activo.

## Verificar la evidencia

Valida los artefactos canónicos incluidos en `results/`:

```bash
npm run verify
```

Valida una reproducción en `runs/local/`:

```bash
npm run verify:runs
```

El verificador comprueba que las detecciones positivas y negativas esperadas siguen siendo ciertas y escribe `detection-matrix.json`, `detection-matrix.csv` y `timing.csv` en el directorio de artefactos elegido.

El gráfico de tiempos es evidencia generada, no una ilustración decorativa. Regenera los SVG de escritorio y móvil junto con su manifiesto de hashes con `npm run render:charts`; usa `npm run verify:charts` en mantenimiento o CI para fallar si los SVG versionados se separan de los JSON medidos.

## Harness de CI

`.github/workflows/quality.yml` ejecuta los tres scripts de medición en paralelo. Es un workflow de evidencia, no una puerta de producción recomendada tal cual:

- `run-eslint.mjs` informa el código de salida distinto de cero del fixture positivo en lugar de ocultarlo;
- `run-qlty.mjs` usa `--no-fail` para poder recoger SARIF de un fixture deliberadamente vulnerable;
- `run-sonar-community.mjs` espera que el scan estricto falle el quality gate.

En un repositorio real la orientación es la contraria: los hallazgos del fixture deberían estar corregidos, el control negativo debería seguir limpio y los quality gates distintos de cero deberían bloquear la rama.

## Nota de seguridad

No despliegues esta aplicación ni copies sus handlers vulnerables a producción. El secreto es falso, pero la construcción SQL, la interpolación HTML, la lectura de archivos, el comando shell y los patrones de `eval` son inseguros a propósito.
