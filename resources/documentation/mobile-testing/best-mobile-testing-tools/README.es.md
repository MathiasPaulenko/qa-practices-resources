# Companion de mejores herramientas de testing mobile

Recurso complementario de [Best Mobile Testing Tools 2026: CI Cost & Failure Data](https://qapractices.com/es/documentation/best-mobile-testing-tools).

El companion tiene dos capas:

1. **Herramientas de decisión ejecutables**: un modelo de coste de device clouds/CI, un resumidor de corridas repetidas y un clasificador de ejecuciones mobile en CI.
2. **Un harness reproducible**: el mismo flujo native-demo de FrontRow implementado para Maestro, Appium, Detox, Espresso y XCUITest.

El dataset público de CI incluido aquí mide **orquestación del workflow**, no fiabilidad del framework. En la ventana muestreada los comandos de Maestro y Appium nunca llegaron a ejecutarse, así que no debe leerse como “Maestro es flaky” ni “Appium es estable”. Esa distinción es precisamente lo que demuestra el dataset.

## Inicio rápido

```bash
cd harness/appium
npm ci
cd ../..

python -m unittest discover scripts -v

python scripts/cost_model.py \
  --android-minutes 300 \
  --ios-minutes 120 \
  --format text

python scripts/measure_flake.py \
  --command "python -c \"import sys; sys.exit(0)\"" \
  --runs 3 \
  --output data/example-flake-runs.csv
```

Las dos pruebas de snippets del artículo también necesitan un checkout hermano de `qa-practices-web`. Sin él, `unittest` reporta esas dos pruebas como omitidas; las pruebas ejecutables del companion sí corren.

## Evidencia de CI de FrontRow

`data/frontrow-ci-runs.csv` y `data/frontrow-ci-summary.json` clasifican las últimas 30 corridas públicas de dos workflows en [`majdukovic/frontrow`](https://github.com/majdukovic/frontrow):

- `Maestro (Android)` — 30 workflows fallidos, 30 omisiones de `Run Maestro suite`, 0 ejecuciones del comando de test.
- `BrowserStack — Appium suite` — 30 workflows verdes, 30 omisiones de `Run Appium suite via BrowserStack`, 0 ejecuciones del comando de test.

`data/frontrow-maestro-build-gate-raw.txt` conserva las líneas con timestamp de la corrida pública `37293895354`. `data/frontrow-maestro-build-gate-excerpt.txt` está verificado como los mismos seis mensajes con solo los timestamps eliminados para legibilidad.

Para regenerar el dataset:

```bash
python scripts/frontrow_ci.py --runs 30
python scripts/render_ci_svg.py
python scripts/render_breakeven_svg.py
```

El script usa la API pública de GitHub. Define `GH_TOKEN` o `GITHUB_TOKEN` para evitar el límite bajo de peticiones anónimas. Los archivos de salida son deterministas para la misma historia muestreada: no contienen timestamp de generación y usan saltos LF para que los hashes sean estables en Windows, macOS y Linux.

## Fixture

La app fixture es [FrontRow](https://github.com/majdukovic/frontrow), publicada con licencia MIT y pineada en `FIXTURE.md` al commit `7c8e827c099803525ccc25bab9cab8fba0bbdddd`. La licencia del repositorio se conserva en `FRONTROW-LICENSE.txt`.

Clónala junto a este companion como `.frontrow`, o pasa rutas explícitas de binarios a los runners:

```bash
git clone https://github.com/majdukovic/frontrow.git .frontrow
cd .frontrow
git checkout 7c8e827c099803525ccc25bab9cab8fba0bbdddd
npm ci
cd android && ./gradlew assembleDebug
```

## Harness del benchmark

| Ruta | Framework | Estado |
|---|---|---|
| `harness/maestro/native-demo.yaml` | Maestro CLI 2.x | Copia byte-verbatim del commit pineado de FrontRow |
| `harness/appium/` | Appium 4.1.0 + WebdriverIO 10.2.0 | Typecheck de TypeScript correcto |
| `harness/detox/` | Detox 20.51.4 | Mismo contrato de IDs; incluye una configuración mínima de emulador Android, pero aún requiere el checkout del fixture y cableado de Jest/build |
| `harness/espresso/NativeDemoEspressoTest.kt` | Espresso 3.7.0 | Copiar en el source set `androidTest` de la app |
| `harness/xcuitest/NativeDemoUITests.swift` | XCTest / XCUIAutomation | Copiar en un target de UI tests de Xcode en macOS |

El flujo compartido es pequeño a propósito: abre la shell de React Native, navega a la pantalla debug, abre la pantalla nativa, incrementa dos veces un contador, cierra y verifica de nuevo la pantalla anfitriona. La pantalla nativa expone los mismos identificadores como `contentDescription` en Android y `accessibilityIdentifier` en iOS.

Para repetir una implementación:

```bash
python scripts/measure_flake.py   --command "maestro test harness/maestro/native-demo.yaml"   --runs 30   --output data/maestro-android-flake-runs.csv
```

En esta iteración no se publica una matriz de flakiness entre frameworks. Publicarla sin ejecutar cada implementación sobre el mismo build pineado sería engañoso.

## Tests discriminables para verificación

La suite está diseñada para fallar cuando se sabotea su lógica central:

- `test_frontrow_ci.py` demuestra que un workflow verde de BrowserStack con el paso de test omitido **no** cuenta como ejecución.
- `test_frontrow_ci.py` demuestra que una puerta de build fallida **no** cuenta como flakiness del framework.
- `test_cost_model.py` rechaza minutos negativos y comprueba precios calculados a mano.
- `test_measure_flake.py` rechaza matrices vacías o malformadas e identifica resultados mixtos como flaky.
- `test_article_snippets.py` compara los bloques TypeScript y transcripts del artículo, normalizados según Markdown, con artefactos LF limpios del companion, y después ejecuta el typecheck TypeScript de Appium cuando las dependencias están instaladas.

Ejecuta todos los tests:

```bash
python -m unittest discover scripts -v
```

## Advertencias del modelo de pricing

`data/device-cloud-pricing.json` usa precios públicos de entrada verificados el 2026-12-23. Excluye descuentos enterprise, impuestos, tiempo de cola, mantenimiento de ingeniería y reintentos por fallos. Los inputs son minutos-dispositivo: una suite de cinco minutos contra diez dispositivos consume cincuenta minutos-dispositivo.

Firebase Test Lab permanece en el modelo solo porque sus precios publicados siguen siendo útiles para planificar migraciones. Está deprecado y se apagará el 2027-09-30; no construyas sobre él una estrategia nueva de largo plazo.
