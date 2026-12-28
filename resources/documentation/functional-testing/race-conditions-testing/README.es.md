# Testing de Condiciones de Carrera — Pack Java Ejecutable de Reproducción

Código companion de [Condiciones de Carrera: Cómo Reproducirlas en Tests](https://qapractices.com/es/documentation/race-conditions-testing/) en QAPractices.

Java 17+ sin dependencias: solo necesitas `javac` y `java`.

## Qué contiene

| Archivo | Qué demuestra |
|---------|---------------|
| `java/UnsafeInventory.java` | Carrera check-then-act: `stock > 0` y `stock--` no son atómicos. `Thread.yield()` amplía la ventana de la carrera durante la corrida de estrés. |
| `java/SafeInventory.java` | El mismo contrato de inventario hecho atómico con `AtomicInteger.compareAndSet`. |
| `java/RaceDemo.java` | Experimento de contador con actualizaciones perdidas y sobreventa entre dos compradores, ambos con ready latch y start gate. Modos: `unsafe`, `inventory-safe`, `safe`, `csv`. |
| `java/RaceDemoTest.java` | Comprobación de regresión sin dependencias para el pack de evidencia. |
| `scripts/generate-evidence.py` | Regenera outputs, CSV y gráficos SVG; `--render-only` redibuja la evidencia de variabilidad y comparación de modos sin repetir Java. |
| `evidence/` | Outputs versionados de la corrida medida que cita la guía. |

## Ejecutarlo

```bash
cd java
javac *.java
java RaceDemo unsafe
java RaceDemo inventory-safe
java RaceDemo safe
```

La corrida insegura debe mostrar un contador por debajo de 400.000 y normalmente algunas rondas con sobreventa. Los valores exactos cambian con el scheduler; esa variabilidad es precisamente la lección. La corrida segura debe conservar los 400.000 incrementos y no vender dos veces la misma unidad.

`inventory-safe` es el arreglo parcial deliberado: el invariante de inventario se mantiene, pero el contador independiente sigue perdiendo actualizaciones. Arreglar una variable compartida nunca corrige otra por accidente.

## Comprobación de regresión

```bash
cd java
javac *.java
java RaceDemoTest
```

Forma esperada del output:

```text
PASS safe counter=400000/400000 oversells=0; unsafe counter=... lost=... oversells=...
```

La rama insegura es el caso discriminable. Si alguien vuelve atómico `UnsafeCounter` por accidente, este test falla porque el pack ya no demuestra la carrera que debería exponer. La rama segura prueba que la misma carga pasa cuando ambas operaciones son atómicas.

## Regenerar la evidencia citada

Desde este directorio:

```bash
python scripts/generate-evidence.py --render-only
```

`--render-only` redibuja los gráficos SVG byte-idénticos desde los outputs versionados y reconstruye `mode-comparison.csv` sin repetir Java. Omite el flag para medir una corrida nueva; el script entonces compila los archivos Java en un directorio temporal y reescribe:

- `evidence/unsafe-output.txt`
- `evidence/inventory-safe-output.txt`
- `evidence/safe-output.txt`
- `evidence/variability-runs.csv`
- `evidence/mode-comparison.csv`
- `evidence/lost-update-variability.svg`
- `evidence/lost-update-variability-mobile.svg`
- `evidence/race-mode-comparison.svg`
- `evidence/race-mode-comparison-mobile.svg`

El CSV no lleva timestamp a propósito: el artefacto registra una corrida medida, no un log acumulativo.

## Recurso relacionado

- [Condiciones de Carrera: Cómo Reproducirlas en Tests](https://qapractices.com/es/documentation/race-conditions-testing/) — la estrategia de reproducción, comparación de oráculos, política de CI y laboratorio de UI asíncrona que este pack Java sostiene.

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.
