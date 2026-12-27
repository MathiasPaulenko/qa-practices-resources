# Servicios de pruebas de rendimiento: companion de evidencia de proveedores

Este companion acompaña a la guía de QA Practices sobre cómo elegir servicios de pruebas de rendimiento. Sustituye al antiguo companion con un script de k6: la guía ya no enseña a escribir una prueba de carga; compara lo que cada proveedor demuestra públicamente antes de que el comprador hable con ventas.

## Qué incluye

- `vendor-evidence-scan.csv` — instantánea de 13 proveedores visibles para compradores hispanohablantes, verificada el 2026-12-27.
- `vendor-evidence-excerpts.csv` — extractos públicos exactos detrás de las señales de compra más fuertes, con URL fuente, idioma, captura y fecha de verificación.
- `vendor-scorecard.csv` — criterios ponderados de evaluación y la puerta de seguridad/privacidad para comparar propuestas escritas.
- `validate_vendor_dataset.py` — validador del esquema y de la calidad mínima de evidencia.
- `test_vendor_dataset.py` — pruebas de control negativo del validador.
- `capture_vendor_evidence.py` — script opcional de Playwright para refrescar las capturas públicas de evidencia.
- `verify_vendor_excerpts_live.py` — comprobación live opcional que verifica cada extracto contra las páginas públicas actualmente renderizadas.
- `generate_vendor_heatmap.py` — generador determinista de los heatmaps SVG de escritorio y móvil.
- `generate_vendor_evidence_summary.py` — generador determinista de los gráficos agregados de brechas de evidencia pública.
- `vendor-evidence-heatmap.svg` / `vendor-evidence-heatmap-mobile.svg` — visualizaciones generadas por proveedor.
- `vendor-evidence-summary.svg` / `vendor-evidence-summary-mobile.svg` — visualizaciones agregadas generadas.
- `captures/*.webp` — capturas recortadas de páginas públicas referenciadas por el dataset de extractos.
- `tests/broken-vendor-evidence-scan.csv` y `tests/broken-vendor-evidence-excerpts.csv` — fixtures inválidos a propósito para los controles negativos.

## Metodología

Una celda describe solo lo que mostraba la página pública citada en la fecha de verificación:

- `yes`: la página publica explícitamente esa categoría de evidencia.
- `partial`: la página da una señal indirecta o incompleta.
- `no`: la evidencia no se encontró en la página pública.

`no` **no** significa que el proveedor carezca de esa capacidad. Significa que un comprador no puede verificarla antes de la primera llamada comercial. El scan no es un ranking, no incluye placements pagados y no pretende agotar el mercado.

Las filas de `vendor-evidence-excerpts.csv` son más estrictas que el scan: conservan el texto exacto que respalda una señal valiosa, como precio público, plazo de entrega, promesa de scripts reutilizables, acreditación o medición antes/después. Las capturas son recortes de evidencia, no prueba independiente; la URL fuente sigue siendo el artefacto primario. Las variantes móviles son recortes más estrechos de la misma captura para que el embed sea legible y no añaden afirmaciones separadas.

## Ejecutar las comprobaciones

```bash
python validate_vendor_dataset.py
python test_vendor_dataset.py
python generate_vendor_heatmap.py
python generate_vendor_evidence_summary.py
```

Salida esperada:

```text
OK vendor-evidence-scan.csv: dataset schema, enums, dates, URLs and evidence notes are valid
OK vendor-evidence-excerpts.csv: exact excerpts, source URLs, captures and dates are valid
....
----------------------------------------------------------------------
Ran 4 tests in <time>s

OK
generated vendor-evidence-heatmap.svg and vendor-evidence-heatmap-mobile.svg
generated vendor-evidence-summary.svg and vendor-evidence-summary-mobile.svg
```

La duración exacta de los tests depende de la máquina. La salida SVG es determinista: si el CSV no cambia, regenerar no debería cambiar los archivos.

Verificación live opcional, que requiere red y Playwright:

```bash
python verify_vendor_excerpts_live.py
```

Una ejecución correcta termina con `checked 15 excerpts across 7 public pages` y exit code 0. Si falta un extracto, la página pública cambió o el dataset necesita refresco.

## Control negativo discriminable

El fixture roto del scan contiene una URL insegura, una URL de evidencia malformada, una fecha de verificación futura, enums inválidos, proveedores duplicados y notas de evidencia pobres. El fixture roto de extractos añade categorías inválidas, URLs fuente incorrectas, capturas inexistentes, explicaciones pobres y extractos duplicados. `test_vendor_dataset.py` debe rechazar ambos. Si una edición futura debilita el validador hasta aceptar cualquiera de esos fixtures, la suite falla; ese es el comportamiento que la verificación puede sabotear.

## Actualizar el scan

1. Reabrir cada página de servicio citada.
2. Actualizar solo afirmaciones visibles en el copy público; no usar llamadas comerciales ni PDFs privados como evidencia pública.
3. Cambiar `verified_on` en cada fila revisada durante la nueva pasada.
4. Refrescar extractos exactos y capturas solo cuando la página pública subyacente los siga mostrando.
5. Ejecutar el validador, los tests, la comprobación live de extractos y ambos generadores SVG.
6. Copiar los SVG regenerados y las capturas seleccionadas a la carpeta de assets del sitio usada por la guía.
