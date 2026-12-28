# CI/CD Pipeline Testing Checklist: Companion

Este companion es un pequeño kit de verificación para la checklist de controles del pipeline. No despliega un servicio real. Demuestra dos cosas más acotadas: el smoke test corre contra un fixture local controlado, y los archivos de referencia de GitHub Actions/GitLab CI conservan la forma estática de los controles que dicen ejemplificar.

La aplicación real de los controles vive fuera del YAML. Los reviewers obligatorios, branches protegidos, variables protegidas y environments protegidos hay que verificarlos en la configuración del proyecto de GitHub o GitLab.

## Archivos

- `workflows/test-and-deploy.yml`: flujo de referencia de GitHub Actions con token read-only por defecto, validación, artifact inmutable, serialización de deploy y referencia a environment.
- `workflows/gitlab-ci.yml`: flujo de referencia de GitLab CI con validación, promoción de artifact, serialización con `resource_group` y referencia a environment.
- `tools/validate_pipeline_controls.py`: validador estático de esas formas de control.
- `tests/test_smoke.py`: smoke test ejecutable. Sin `SMOKE_BASE_URL` levanta un fixture local; con la variable definida apunta a esa base URL.
- `tests/test_validate_pipeline_controls.py`: tests positivos y negativos del validador.
- `tools/capture_evidence.py`: regenera los transcripts de evidencia archivados; aborta sin escribir nada si un drill no produce el fallo esperado.
- `tests/test_evidence_transcripts.py`: tests anti-drift que re-ejecutan los sabotajes del validador y los comparan byte a byte con los transcripts archivados.
- `evidence/`: transcripts verbatim de corridas en verde y drills negativos, con hashes sha256 en `evidence/manifest.json`.

## Evidencia archivada

El directorio `evidence/` es lo que la checklist entiende por archivar el resultado observable de un drill. Las corridas en verde (`pytest-pass.txt`, `validator-github-pass.txt`, `validator-gitlab-pass.txt`) conviven con corridas en rojo donde se saboteó un control en una copia temporal: token de deploy con escritura, concurrency group ausente, `resource_group` eliminado, cadena de dependencia de artifacts rota y un objetivo de smoke enfermo. Cada transcript de drill muestra el control fallando por nombre mientras el resto sigue pasando.

Regenéralos con `python tools/capture_evidence.py`. El tiempo de pytest y los puertos loopback están normalizados para que corridas idénticas produzcan bytes idénticos; todo lo demás es stdout verbatim.

## Ejecutar localmente

```bash
python -m pip install -r requirements.txt
python -m pytest tests -q
python tools/validate_pipeline_controls.py workflows/test-and-deploy.yml --platform github
python tools/validate_pipeline_controls.py workflows/gitlab-ci.yml --platform gitlab
```

El smoke test usa solo loopback local salvo que definas explícitamente `SMOKE_BASE_URL`. Hace lecturas GET de solo lectura; no crea pedidos ni modifica estado remoto.

## Caso discriminable

El validador está diseñado para fallar cuando un control desaparece. Por ejemplo, cambiar `contents: read` por `contents: write` en el workflow de GitHub debe hacer fallar `token-read-only`, y quitar `resource_group` del job de deploy de GitLab debe hacer fallar `serialized-deployment-resource-group`. Esos caminos negativos están cubiertos en `tests/test_validate_pipeline_controls.py`.

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.
