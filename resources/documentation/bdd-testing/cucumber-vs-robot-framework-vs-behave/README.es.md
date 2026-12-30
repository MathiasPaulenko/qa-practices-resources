# Cucumber vs Robot Framework vs Behave — Comparativa ejecutable

Recurso companion de [Cucumber vs Robot Framework vs Behave](https://qapractices.com/es/documentation/cucumber-vs-robot-framework-vs-behave/).

Este repositorio ejecuta el mismo contrato de login con tres herramientas BDD contra una API Flask local y versionada:

- **Cucumber JVM 8.1.0** con REST Assured 7.0.1 y JUnit 6.1.3
- **Robot Framework 7.5.1** con RequestsLibrary 0.9.7
- **Behave 1.3.3** con requests 2.34.2

La comparativa es ejecutable, no ilustrativa. `evidence/run-matrix.json` contiene la medición usada por el artículo y `evidence/logs/` guarda salidas reales de éxito y de fallos inducidos.

## Contrato bajo prueba

La API de `api/app.py` expone:

- `GET /api/v1/health`
- `POST /api/v1/test-users`
- `POST /api/v1/auth/login`
- `GET /api/v1/dashboard`

Un usuario de prueba con email `qa@qapractices.com` y password `ValidPass!2026` inicia sesión, recibe un bearer token y lee una respuesta de dashboard que contiene `Welcome to QA Practices`.

## Estructura

```text
api/                 # API Flask de login y tests de contrato
cucumber-jvm/        # Proyecto Maven con Cucumber + REST Assured
robot-framework/     # Robot Framework con RequestsLibrary
behave/              # Behave con requests
scripts/             # Script de medición y captura de fallos
evidence/            # Salidas medidas canónicas y reportes generados
```

## Prerrequisitos

- Java 17+ y Maven 3.9+
- Python 3.12+
- Un único entorno virtual para las herramientas de Python

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows PowerShell
python -m pip install -r api/requirements.txt -r robot-framework/requirements.txt -r behave/requirements.txt
```

Comprueba el contrato de la API antes de ejecutar las suites BDD:

```bash
python -m unittest api.test_app -v
```

## Ejecutar las suites

Arranca la API en una terminal:

```bash
python api/app.py
```

Ejecuta Cucumber JVM en otra terminal:

```bash
cd cucumber-jvm
mvn test -Dtest=RunCucumberTest
```

Ejecuta Robot Framework:

```bash
cd robot-framework
python -m robot --variable BASE_URL:http://127.0.0.1:8080 tests/login.robot
```

Ejecuta Behave:

```bash
cd behave
python -m behave features/login.feature
```

## Script de medición

El script arranca la API, ejecuta cada suite, mide el tiempo con cachés calientes, copia los reportes generados y captura fallos inducidos:

```bash
python scripts/run_comparison.py --runs 5 --output-root runs/local --experiment-date local --include-failures
```

Las reproducciones normales deben escribir en `runs/`. El directorio canónico `evidence/` solo se sobrescribe durante mantenimiento deliberado:

```bash
python scripts/run_comparison.py --runs 5 --output-root evidence --experiment-date YYYY-MM-DD --include-failures
```

## Medición registrada

Capturada el 2026-12-29 en Windows 11, Python 3.12.10, OpenJDK 21.0.13.1 y Maven 3.9.9. Son cinco ejecuciones locales con cachés calientes de un escenario pequeño, no benchmarks universales. Cucumber incluye el arranque de Maven y de la JVM.

| Herramienta | Tiempo mediano del comando | Dependencias directas | Líneas de glue no vacías | Reportes en la configuración del companion |
| --- | ---: | ---: | ---: | --- |
| Cucumber JVM + REST Assured | 4,893 s | 8 | 55 | HTML de 951.044 bytes + XML JUnit de 750 bytes |
| Robot Framework + RequestsLibrary | 0,471 s | 3 | 0 líneas de glue separadas | XML output de 7.777 bytes + log HTML de 244.983 bytes + report HTML de 248.393 bytes |
| Behave + requests | 0,277 s | 2 | 28 | XML JUnit de 980 bytes |

## Evidencia de fallos

`evidence/logs/` contiene tres logs de éxito y doce logs de fallos inducidos:

- API caída para cada herramienta
- Step indefinido en Cucumber y Behave
- Import de RequestsLibrary eliminado en Robot Framework
- Credenciales inválidas para cada herramienta
- Bearer token ausente para cada herramienta

Esos archivos son la fuente de la comparación de diagnóstico del artículo. La evidencia publicada normaliza rutas y hostnames específicos de la máquina; el comportamiento de los tests, los exit codes, los tiempos y la estructura de los reportes no cambian.

## CI

El workflow ejecutable está en la raíz del repositorio, en `.github/workflows/bdd-comparison.yml`. Tiene path filters hacia este companion, arranca la API Flask, ejecuta los tests de contrato y las tres suites BDD, y sube los reportes generados. La copia antigua del workflow dentro de este directorio se eliminó porque GitHub Actions no ejecuta workflows ubicados bajo `resources/`. El 2026-12-29 el workflow terminó en verde localmente bajo `act` 0.2.99; `evidence/ci-act-summary.txt` conserva las líneas relevantes de la transcripción.

## Versiones

| Herramienta | Versión |
| --- | --- |
| Cucumber JVM | 8.1.0 |
| REST Assured | 7.0.1 |
| JUnit | 6.1.3 |
| Maven Surefire | 3.7.0 |
| Robot Framework | 7.5.1 |
| robotframework-requests | 0.9.7 |
| Behave | 1.3.3 |
| requests | 2.34.2 |
| Flask | 3.1.3 |
