# Checklist de Hotfix Deployment — Companion

Companion ejecutable del recurso [Checklist de Hotfix Deployment](https://qapractices.com/es/checklists/hotfix-deployment-testing-checklist).

Los scripts cubren las dos comprobaciones de hotfix que más fácil se tuercen bajo presión: si la rama contiene de verdad solo el fix acordado y si producción está sirviendo realmente la versión que acabas de desplegar. El harness incluye controles negativos porque un verificador que no puede fallar es decoración.

## Archivos

| Archivo | Contenido |
|---|---|
| `checklist-items.csv` | Los 71 ítems de la checklist con área, riesgo y gate, listos para importar en un ticket de incidente o spreadsheet |
| `scripts/hotfix-scope-check.sh` | Guardia de alcance en git para una rama de hotfix: base correcta, al menos un commit de fix, conteo de commits y archivos dentro de límites explícitos |
| `scripts/post-deploy-verify.sh` | Verificador con curl + Node de que el endpoint responde, reporta la `version` esperada y se mantiene dentro del límite de latencia que le pases |
| `mock-health-server.mjs` | Servidor local determinista de health usado para probar casos pass, versión incorrecta, versión ausente y respuesta lenta |
| `verify-companion.sh` | Construye fixtures de git, ejecuta ambos scripts y compara cada salida byte por byte contra los transcripts versionados |
| `evidence/hotfix-scope-*.txt` | Transcripts esperados del guard de alcance para ramas limpias, sin commits, multi-commit, scope creep y base equivocada |
| `evidence/post-deploy-verify-*.txt` | Transcripts esperados post-deploy para pass, versión incorrecta, versión ausente y respuesta lenta |

## Uso

Ejecuta la guardia de alcance con el repositorio revisado como directorio de trabajo. Copia `scripts/hotfix-scope-check.sh` dentro de ese repositorio o invócalo por ruta absoluta desde este checkout del companion. El default estricto es un commit; usa límites explícitos cuando un fix acotado necesite legítimamente más de un commit o archivo.

```bash
cd /path/to/target-repo
/path/to/companion/scripts/hotfix-scope-check.sh v1.2.3 hotfix/1.2.4 --max-commits 1 --max-files 1
```

Ejecuta el verificador de despliegue contra tu propio health endpoint. El tercer argumento es un techo de latencia en milisegundos, no un umbral universal de rollback.

```bash
./scripts/post-deploy-verify.sh https://api.yourdomain.com/health 1.2.4-hotfix 500
```

Ejecuta el harness local antes de confiar en cambios de los scripts:

```bash
./verify-companion.sh
```

El harness crea repositorios git temporales, levanta el mock server y espera que la salida coincida exactamente con `evidence/`. `CAPTURE_EVIDENCE=1 ./verify-companion.sh` regenera esos transcripts cuando el cambio de salida es intencional; revisa el diff antes de quedártelo.

## Requisitos

- `bash`
- `git` para la guardia de alcance
- `curl` y Node.js para el verificador de despliegue

## Códigos de salida

| Código | Significado |
|--------|-------------|
| 0 | Todas las verificaciones pasan |
| 1 | Error de uso, ref ausente o endpoint inalcanzable |
| 2 | Verificación falló — trátala como evidencia del deploy, no como un bug del script |

Recurso en el sitio: [qapractices.com/es/checklists/hotfix-deployment-testing-checklist](https://qapractices.com/es/checklists/hotfix-deployment-testing-checklist)
