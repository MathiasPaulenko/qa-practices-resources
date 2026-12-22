# Comandos Git para QA — Companion

Evidencia ejecutable del [Cheat Sheet de comandos Git para QA](https://qapractices.com/es/documentation/git-commands-qa-cheat-sheet/) en QAPractices.com.

Los scripts construyen un repositorio fixture determinista que cuenta una historia de QA: `v1.0.0` salió con el cálculo de checkout correcto, un refactor entre las dos releases eliminó sin querer el paso del descuento y `v2.0.0` se publicó con la regresión. Dos ramas extra cuentan la historia del force-push: `pr-42` es el pull request tal como lo descargó el tester (basado en `v1.0.0`), y `pr-42-v2` es el mismo PR después de que el autor rebasara sobre la main movida y ajustara un parche a mitad del rebase. Las fechas de autor y committer están fijadas, así que los hashes de los commits — y los transcripts que dependen de ellos — se reproducen byte a byte.

## Contenido

| Archivo | Qué es |
|---|---|
| `build-fixture-repo.sh` | Crea el repo fixture: 8 commits, dos tags anotados y una regresión sembrada |
| `check.sh` | El check de bisect: exit 0 cuando el cálculo es correcto, 1 cuando está roto |
| `run-demo.sh` | Construye el fixture en un directorio temporal y captura los cuatro transcripts en `outputs/` |
| `verify-outputs.sh` | Regenera todo y compara contra los transcripts versionados |
| `outputs/release-scope.txt` | `git log`/`git diff` entre `v1.0.0` y `v2.0.0` — el flujo de acotar la regresión |
| `outputs/bisect-run-transcript.txt` | Sesión completa de `git bisect run` aislando el commit malo en dos checks automáticos |
| `outputs/reflog-recovery.txt` | `git reflog` recuperando un commit destruido por `git reset --hard` |
| `outputs/range-diff.txt` | `git range-diff` comparando la rama del PR probada contra su rebase force-pusheado — el flujo de acotar el retest |

## Uso

```bash
bash run-demo.sh        # reconstruye el fixture y escribe outputs/
bash verify-outputs.sh  # imprime "outputs verified: all four transcripts reproduce byte for byte"
```

Para explorar el fixture a mano, constrúyelo en algún directorio y entra:

```bash
bash build-fixture-repo.sh /tmp/checkout-fixture
cd /tmp/checkout-fixture
cp /path/to/check.sh ./check.sh   # sin trackear a propósito: sobrevive los checkouts de bisect
git bisect start && git bisect bad v2.0.0 && git bisect good v1.0.0
git bisect run bash ./check.sh
git bisect reset

# la historia del force-push:
git range-diff pr-42...pr-42-v2
```

La copia de `check.sh` sin trackear es un detalle de practitioner real: bisect hace checkout de cada commit candidato, pero los archivos untracked permanecen en el árbol de trabajo, así que el script de verificación no necesita existir en la historia del repo.

## Entorno canónico

Los transcripts se capturaron con git 2.56.0 y GNU bash 5.3 en Git Bash para Windows. Los hashes son estables en cualquier máquina porque todas las fechas están fijadas, pero el texto exacto de algunos mensajes (errores de `ls`, conteos de pasos de bisect) puede variar con la plataforma. `verify-outputs.sh` avisa mostrando el diff, no bloqueando: un diff que solo afecta al texto es una diferencia de entorno; cualquier diff estructural es drift real de la evidencia.

## Caso discriminable

`bisect-run-transcript.txt` debe terminar con el commit `Refactor total calculation into steps` como primer commit malo. Para sabotearlo: edita `build-fixture-repo.sh` de modo que el refactor conserve la línea del descuento (`net=$(( subtotal * (100 - discount_pct) / 100 ))`) — entonces no existe ningún commit malo en el rango, el transcript diverge y `verify-outputs.sh` falla. Ese es el control negativo que mantiene la evidencia honesta.
