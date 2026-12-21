# Auditoría de documentación QA — Companion

Companion ejecutable para [Auditoría de documentación QA: qué conservar o borrar](https://qapractices.com/es/documentation/qa-documentation-guide).

Es un **fixture controlado**, no un repositorio real de un cliente ni una estadística de industria. Sirve para ejecutar la maquinaria de auditoría, inspeccionar las mismas señales que muestra la guía y adaptar el método a tu propia carpeta de documentación.

## Contenido

| Archivo | Propósito |
|---|---|
| `audit_docs.py` | Script de Python stdlib que escanea archivos Markdown y emite señales de inventario como CSV. |
| `fixture-docs/` | Doce documentos QA controlados: archivos actuales, desactualizados, duplicados, notas huérfanas y registros de compliance. |
| `inventory.csv` | Output determinista generado con el comando de abajo. |
| `decision-ledger.csv` | Decisión humana para cada documento escaneado: conservar, enlazar, fusionar, archivar o borrar. |
| `test_audit_docs.py` | Tests unitarios, incluido un control negativo sin señales de higiene. |

## Ejecutarlo

Python 3.12 o superior. No requiere paquetes externos.

```bash
python audit_docs.py fixture-docs --out inventory.csv --as-of 2026-12-21
```

Después verifica el comportamiento:

```bash
python -m unittest test_audit_docs.py
```

El fixture usa `--as-of 2026-12-21` para que el output sea estable. En un repositorio real puedes omitir ese argumento y el script usará la fecha actual.

## Qué detecta el script

El escaneo reporta señales objetivas de higiene: owner, lector, decisión, trigger o fecha de revisión faltantes; documentos vivos desactualizados; documentos huérfanos; y duplicados exactos o aproximados. No decide qué borrar. `decision-ledger.csv` es el paso humano: las señales son evidencia, no un veredicto automático.

Chequeo discriminable para verificación futura: `test_fixture_detects_expected_signals` debe fallar si se elimina la detección de duplicados, huérfanos o fechas viejas. `test_negative_control_clean_portfolio_has_no_signals` debe fallar si el scanner empieza a reportar ruido en un portfolio limpio de dos documentos.
