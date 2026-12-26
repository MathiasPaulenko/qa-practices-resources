# Guía de Test Coverage — Companion

Recurso complementario de la [Guía de Test Coverage](https://qapractices.com/es/documentation/test-coverage-guide).

Este proyecto ejecuta el mismo módulo de pricing de pagos con cuatro formas distintas de suite de tests y conserva la evidencia medida en artefactos versionados. Sirve para ver por qué statement coverage, branch coverage, diff coverage y mutation score responden preguntas diferentes.

## Medición de referencia

| Suite | Tests | Statement coverage | Branch coverage | Mutation score |
|---|---:|---:|---:|---:|
| `happy_path` | 1 | 70,7% | 33,3% | no significativo |
| `no_assertions` | 3 | 100,0% | 100,0% | 31,6% |
| `branch_complete` | 11 | 100,0% | 100,0% | 83,5% |
| `risk_based` | 13 | 100,0% | 100,0% | 93,7% |

El denominador de mutación es 79 mutantes en cada suite medida. El ejemplo central es `payments.pricing.x_member_discount_cents__mutmut_3`: cambiar `>=` por `>` en el umbral del descuento de miembros sobrevive a `branch_complete`, pero `risk_based` lo mata.

La demo del gate añade una rama de cupón `FLASH15` sin tests encima de la suite `risk_based` ya medida:

| Modo de diff-cover | Líneas cambiadas cubiertas | Líneas faltantes | Gate al 80% |
|---|---:|---|---|
| modo de líneas por defecto | 50% | 29 | falla |
| `--branch-coverage` | 0% | 28-29 | falla |

El primer informe oculta la rama `subtotal_cents >= 2_000` porque la línea del `if` sí se ejecuta. El informe con ramas es el gate de PR más seguro. `artifacts/diff-cover-line.html` y `artifacts/diff-cover-branch.html` conservan ese mismo contraste como reportes HTML independientes.

## Contenido

- `src/payments/pricing.py` — módulo de pricing con descuentos de miembros, cupones, envío e IVA
- `suites/happy_path/` — un único test amplio de camino feliz
- `suites/no_assertions/` — llamadas que ejecutan todas las ramas sin verificar nada
- `suites/branch_complete/` — suite completa por ramas, pero sin sondas de umbral
- `suites/risk_based/` — suite completa por ramas con comprobaciones de límites e integración
- `scripts/measure_coverage.py` — escribe informes normalizados y `coverage-metrics.csv`
- `scripts/measure_mutation.py` — ejecuta mutmut contra las tres suites de cobertura completa en copias temporales aisladas
- `scripts/run_diff_gate_demo.py` — recrea el diff del cupón sin tests en un repositorio git temporal
- `scripts/generate_coverage_svg.py` — regenera los dos gráficos SVG desde los CSV y los artefactos de diff-cover
- `artifacts/` — evidencia estable y revisable usada por la guía
- `tests/test_artifact_contracts.py` — protege las afirmaciones medidas contra cambios accidentales
- `.github/workflows/coverage-gate.yml` — gate mínimo de pull request con diff coverage consciente de ramas

## Requisitos

- Python 3.13+ (la medición canónica usó Python 3.15.2)
- Git 2.56 o una versión reciente compatible
- Los paquetes fijados en `requirements.txt`: pytest 9.2.0, coverage.py 7.18.0, pytest-cov 7.1.0, mutmut 3.10.0 y diff-cover 12.0.0

Crea un entorno aislado:

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt  # Windows
# .venv/bin/python -m pip install -r requirements.txt    # Linux/macOS
```

## Reproducir la evidencia

Ejecuta los scripts desde este directorio y en este orden:

```bash
.venv/Scripts/python scripts/measure_coverage.py
.venv/Scripts/python scripts/run_diff_gate_demo.py
.venv/Scripts/python scripts/measure_mutation.py
.venv/Scripts/python scripts/generate_coverage_svg.py
```

En Linux o macOS, sustituye `.venv/Scripts/python` por `.venv/bin/python`. El paso de mutación tarda unos minutos porque evalúa 79 mutantes en cada una de las tres suites. Cada suite corre en su propia copia temporal; el repositorio no guarda cachés de mutantes.

`measure_mutation.py` busca primero el ejecutable `mutmut` junto al intérprete de Python activo y después en `PATH`. Esto importa en Windows, porque usar el console script instalado evita los problemas de `spawn` de multiprocessing que aparecen al lanzar el módulo indirectamente desde algunos shells.

## Verificar el contrato de artefactos

```bash
.venv/Scripts/python -m pytest tests -q
```

Los tests de artefactos fallan si cambian los números medidos, si el mutante de umbral deja de separar `branch_complete` de `risk_based`, si el informe diff con ramas pierde el fallo `28-29`, si los reportes HTML pierden el contraste entre líneas y ramas, o si los SVG dejan de citar las fuentes CSV.

Cambios útiles para experimentar:

- Borra las aserciones exactas de umbral en `suites/risk_based/test_pricing_risk_based.py`; el mutante de límite debería volver a sobrevivir.
- Quita `--branch-coverage` del gate diff; el predicado del cupón sin tests queda solo parcialmente visible.
- Añade aserciones reales a `no_assertions`; su mutation score sube aunque su cobertura ya era del 100%.

## Leer los mutantes supervivientes

No conviene tratar el 100% de mutation score como objetivo. Algunos supervivientes aportan poco o son efectivamente equivalentes, como un mensaje de excepción modificado o una mutación que solo afecta a un comportamiento inalcanzable desde el contrato público. En la ejecución canónica, `risk_based` conserva cinco supervivientes; `artifacts/mutation-survivors-risk_based.txt` los lista para revisarlos en lugar de ocultarlos.

## Entorno canónico de medición

Los artefactos versionados se generaron en Windows build 10.0.26300.10251 con Python 3.15.2, Git 2.56.0.windows.4, pytest 9.2.0, coverage.py 7.18.0, pytest-cov 7.1.0, mutmut 3.10.0 y diff-cover 12.0.0. El formato del terminal puede variar un poco entre plataformas; el contrato numérico no debería cambiar.
