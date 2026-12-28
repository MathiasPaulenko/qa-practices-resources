# Plantilla de reporte de pentest — Companion

Archivos independientes para la [Plantilla de reporte de pentest con retest verificable](https://qapractices.com/es/templates/penetration-test-report-template/) de QAPractices.

## Contenido

- `pentest-report-template.md` — reporte en blanco orientado a cliente, con alcance, limitaciones, narrativa de ataque y cierre de retest.
- `sample-pentest-report.md` — ejemplo completado de Meridian Retail, ficticio, con la misma estructura.
- `evidence/retest-password-reset-seed-42.mp4` — video recortado del retest de reset con seed.
- `evidence/retest-password-reset-keyframes-seed-42.webp` — resumen visual de seis fotogramas de la misma corrida.
- `evidence/retest-password-reset-seed-42.json` — manifiesto legible por máquina con tokens, marcas de tiempo, estados y hashes.
- `evidence/retest-password-reset-seed-42-timeline.svg` y su variante `-mobile` — timelines de estados generadas directamente desde el manifiesto.
- `evidence/download-preview-pdf-en.webp`, `evidence/download-preview-pdf-es.webp` y sus variantes `-mobile` — previews renderizadas desde los PDF publicados.
- `evidence/download-previews.json` — manifiesto de procedencia para los PDF de entrada y las previews generadas.
- `tests/capture_retest_closure_evidence.py` — script que recaptura video, fotogramas y manifiesto.
- `tests/render_retest_evidence_timeline.py` — script que regenera la timeline desde el manifiesto.
- `tests/test_password_reset_retest_closure.py` — retest ejecutable de Playwright para replay, expiración e invalidación de sesión.
- `tests/requirements.txt` — dependencias Python fijadas.

## Ejecutar el retest

```bash
pip install -r tests/requirements.txt
python -m playwright install chromium
python -m pytest tests/test_password_reset_retest_closure.py -q
```

El spec corre contra `https://qapractices.com` por defecto. Para probar una build local u otra fixture compatible, define `QAP_BASE_URL`:

```bash
QAP_BASE_URL=http://localhost:4317 python -m pytest tests/test_password_reset_retest_closure.py -q
```

Verificado el 2026-12-24 con pytest 8.3.5 y Playwright 1.65.3: `1 passed in 6.31s`.

## Recapturar la evidencia

```bash
python tests/capture_retest_closure_evidence.py
```

El script reescribe el video, los fotogramas y el manifiesto de captura dentro de `evidence/`. Después de recapturar, ejecuta `python tests/render_retest_evidence_timeline.py` para refrescar la timeline. Si `qa-practices-web` está clonado junto a este repositorio, el script de captura también sincroniza las copias web dentro de `src/assets/`; las previews de PDF se regeneran allí porque los PDF publicados son assets de la web.

## Cómo usar los archivos del reporte

1. Completa alcance y autorización escrita antes de redactar hallazgos.
2. Declara las limitaciones; definen lo que el reporte no significa.
3. Escribe la narrativa de ataque antes de pulir hallazgos individuales.
4. Mantén los vectores CVSS correctos y usa el impacto para el contexto de negocio.
5. Cierra hallazgos solo con evidencia observable posterior al despliegue.
6. Enmascara credenciales, tokens y datos de clientes sin borrar los IDs de evidencia.

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.
