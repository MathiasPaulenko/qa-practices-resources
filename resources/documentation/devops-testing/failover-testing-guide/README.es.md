# Guía de Failover — Companion

Recurso companion de la [Guía de Failover](https://qapractices.com/es/documentation/failover-testing-guide/).

Este companion es un laboratorio pequeño de failover. Ejecuta dos simulacros desechables con Docker y guarda la evidencia cruda en archivos JSON/CSV versionados: un failover de PostgreSQL primary/replica con sondas de escritura y lectura, y un failover activo/pasivo detrás de HAProxy con sondas HTTP. El objetivo no es demostrar que el failover sea rápido. Es mostrar exactamente dónde aparecen el tiempo de recuperación y la pérdida de datos.

## Medición de referencia — 2026-12-26

### Failover de PostgreSQL 15.20

| Medición | Resultado |
|---|---:|
| Fallo a primera sonda de escritura degradada | 4.235 ms |
| Fallo a promoción completada | 2.142 ms |
| Fallo a primera escritura correcta | 13.042 ms |
| Promoción a primera escritura correcta | 10.900 ms |
| Inicio del failback a primera escritura correcta | 1.468 ms |
| Lag de replicación en el corte | 1.936 bytes |
| Ventana de lecturas stale | 4.747 ms |
| Escrituras probe committed perdidas | 11 |
| Errores de escritura visibles antes de recuperar | 3 |

La primera escritura degradada está condicionada por el timeout de 4 segundos de la sonda. La promoción terminó en unos dos segundos, pero la primera escritura correcta llegó once segundos después. Ese hueco es la lección importante: un evento de promoción de base de datos no equivale a recuperación de la aplicación.

El simulacro desconecta deliberadamente el standby antes del corte. Las escrituras 13-23 hicieron commit en el primary viejo pero nunca llegaron a la réplica, así que promoverla sacrificó esas filas probe. La sonda de lectura también observó lecturas stale durante unos 4,7 segundos mientras el primary viejo todavía aceptaba escrituras.

### Failover activo/pasivo con HAProxy 3.0.33

| Medición | Resultado |
|---|---:|
| Parada del backend al primer HTTP 503 | 919 ms |
| Parada del backend al primer éxito en backup | 2.263 ms |
| Reinicio al primer éxito en primary | 599 ms |
| Errores HTTP visibles para el usuario | 3 |

El drill de load balancer usa `inter 500ms fall 2 rise 1` y `retries 0`. Sin reintentos, las peticiones enviadas al backend activo muerto aparecen como HTTP 503 hasta que el health check lo marca como caído. Un proxy con reintentos puede ocultar parte de esos errores; ese es un contrato de failover distinto, no una mejora gratuita.

Una reproducción del 2026-12-27 repitió la forma importante, no los milisegundos exactos: PostgreSQL volvió a perder 11 escrituras probe committed con 1.936 bytes de lag, el tramo promoción→primera escritura correcta fue 11.986 ms y HAProxy produjo 3 errores visibles antes de que el backup respondiera en 2.255 ms. La reproducción de terminal y su manifiesto registran esa corrida verde de extremo a extremo.

## Contenido

| Ruta | Propósito |
| --- | --- |
| `postgres/init-primary.sh` | Inicializa la tabla probe, el usuario probe, el usuario de replicación y el replication slot. |
| `postgres/basebackup-replica.sh` | Construye un standby o un nodo reincorporado con `pg_basebackup` dentro de un contenedor desechable. |
| `postgres/write-probe.sh` | Escribe filas probe con timestamp mediante el failover `target_session_attrs=read-write` de libpq. |
| `postgres/read-probe.sh` | Lee la réplica continuamente y registra el estado de recovery además del probe más reciente visible. |
| `postgres/replication-lag.sql` | Consulta compacta de lag sobre `pg_stat_replication` para un primary real. |
| `scripts/postgres_failover_drill.py` | Orquesta el drill de PostgreSQL y escribe la evidencia JSON/CSV. |
| `haproxy/haproxy.cfg` | Configuración activo/pasivo de HAProxy usada por el drill de servicio. |
| `haproxy/backend-a/`, `haproxy/backend-b/` | Backends nginx mínimos cuyo body identifica el nodo activo. |
| `scripts/lb_failover_drill.py` | Orquesta el drill de HAProxy y escribe la evidencia JSON/CSV. |
| `scripts/render_failover_timeline.py` | Regenera las timelines SVG desktop y mobile a partir del CSV/JSON medido. |
| `scripts/render_failover_consistency.py` | Regenera el SVG de consistencia que compara escrituras committed con visibilidad en la réplica. |
| `scripts/render_lb_transition.py` | Regenera el SVG de transición de backends HAProxy desde las filas de sondas HTTP. |
| `scripts/capture_failover_terminal_evidence.py` | Repite los drills con una fecha nueva, captura stdout con timestamps y renderiza el mp4 de terminal más su manifiesto. |
| `scripts/failover-drill-runbook.sh` | Ejecuta ambos drills, renderiza la evidencia SVG y corre los tests de contrato de artefactos. |
| `scripts/lb-healthcheck-poll.sh` | Loop manual de polling para un endpoint real de staging o load balancer. |
| `litmus/chaosengine-pod-delete.yaml` | Disparador opcional de pod-delete con LitmusChaos para un deployment de Kubernetes llamado `payments`. |
| `evidence/` | Artefactos JSON/CSV canónicos y de reproducción, más el manifiesto de captura de terminal con timestamps. |
| `artifacts/` | Visualizaciones SVG y mp4 de terminal generados desde la evidencia, no dibujados ni editados a mano. |
| `tests/test_artifact_contracts.py` | Protege el contrato de evidencia y las afirmaciones de la guía. |
| `scripts/dr-drill-runbook.sh` | Solo wrapper de compatibilidad; la recuperación completa desde backup queda fuera de este companion. |

## Requisitos

- Docker 29.x o una instalación reciente compatible de Docker Engine/Desktop
- Python 3.11+ (la ejecución de referencia usó Python 3.15.2)
- pytest 8.x o superior si quieres ejecutar los tests de contrato
- Bash para el wrapper opcional del runbook
- Pillow 10+ y ffmpeg/ffprobe en PATH solo si quieres recapturar el mp4 de terminal

Los scripts descargan o reutilizan estas imágenes:

- `postgres:15-bookworm` — PostgreSQL 15.20 en la ejecución de referencia
- `haproxy:3.0-alpine` — HAProxy 3.0.33 en la ejecución de referencia
- `nginx:1.27-alpine` — nginx 1.27.5 en la ejecución de referencia

## Reproducir la evidencia

Ejecuta los scripts de Python desde este directorio:

```bash
python scripts/postgres_failover_drill.py --date 2026-12-26
python scripts/lb_failover_drill.py --date 2026-12-26
python scripts/render_failover_timeline.py --date 2026-12-26
python scripts/render_failover_consistency.py --date 2026-12-26
python scripts/render_lb_transition.py --date 2026-12-26
python -m pytest -q tests/test_artifact_contracts.py
```

También puedes ejecutar toda la suite con Bash:

```bash
DATE=2026-12-26 ./scripts/failover-drill-runbook.sh
```

Usa una fecha nueva para generar otro paquete de evidencia. Añade `--keep` a cualquiera de los drills de Python, o `KEEP=1` al runbook, si quieres inspeccionar los contenedores antes de la limpieza.

Los drills crean y eliminan objetos Docker desechables con nombres explícitos que empiezan por `failover-`. No reutilices esos nombres para nada importante. El drill de PostgreSQL elimina sus propios volúmenes durante la limpieza.

Para recapturar la reproducción de terminal con un bundle nuevo, ejecuta:

```bash
python scripts/capture_failover_terminal_evidence.py --date 2026-12-27
```

## Qué mirar en los artefactos

- `evidence/postgres-failover-probes-2026-12-26.csv` — una fila por intento de escritura: estado, latencia, host elegido, secuencia probe, LSN y error.
- `evidence/postgres-read-probes-2026-12-26.csv` — una fila por lectura de réplica: estado de recovery, escritura visible más reciente y si estaba stale comparada con el log de escrituras.
- `evidence/postgres-failover-drill-2026-12-26.json` — timeline de eventos, configuración, modelo de medición, métricas y secuencias perdidas.
- `evidence/lb-failover-probes-2026-12-26.csv` — una fila por sonda HTTP: estado, latencia, backend que respondió y error.
- `evidence/lb-failover-drill-2026-12-26.json` — versiones de HAProxy/nginx, health checks, eventos y métricas derivadas.
- `artifacts/postgres-failover-timeline-2026-12-26.svg` — visualización desktop generada desde los datos de PostgreSQL.
- `artifacts/postgres-failover-timeline-mobile-2026-12-26.svg` — variante para layout estrecho de la misma visualización.
- `artifacts/postgres-consistency-evidence-2026-12-26.svg` — escrituras committed frente a visibilidad en réplica, con las secuencias perdidas rodeadas.
- `artifacts/lb-backend-transition-2026-12-26.svg` — vista por carriles de cada sonda HTTP entre activo, backup, error y failback.
- `artifacts/failover-terminal-run-2026-12-27.mp4` — reproducción de terminal de los drills y tests de contrato, renderizada desde stdout con timestamps.
- `evidence/failover-terminal-capture-2026-12-27.json` — timings exactos de comandos, exit codes, hash de salida y metadatos ffprobe detrás de la reproducción de terminal.
- `evidence/*2026-12-27*` — bundle independiente de reproducción referenciado por la captura de terminal.

## Comprobaciones negativas incorporadas

El harness está diseñado para fallar cuando desaparece el comportamiento interesante. La partición de replicación tiene que producir al menos una fila probe committed perdida; la sonda de lectura tiene que observar una fila stale antes de la promoción; y la sonda de load balancer tiene que ver ambos backends además de al menos un error visible para el usuario. La suite también ejecuta el ejemplo copiado `postgres/replication-lag.sql` contra PostgreSQL 15 para que un drift SQL roto no pase en silencio. Para discriminar los tests de artefactos, elimina las filas de error de una copia del CSV de escritura, marca todas las lecturas como no stale, borra las filas `backend-b` del CSV HTTP o renombra una columna en el ejemplo SQL — cada mutación debería romper un test de contrato distinto.

## Límites del laboratorio

Es un laboratorio portable de fallos, no un benchmark de producción. La red de Docker Desktop, la espera controlada antes de promover, el timeout de 4 segundos de la sonda y el volumen pequeño de escrituras influyen en las mediciones. Repítelo en tu propio entorno antes de usar los números como gate de release.

La reincorporación de PostgreSQL se reconstruye con `pg_basebackup` porque es simple y portable. Un runbook de producción puede usar `pg_rewind`, un gestor de replicación o un flujo completo de aprovisionamiento. Prueba ese camino real; este drill no lo demuestra por sí solo.

LitmusChaos se incluye solo como disparador opcional de inyección de fallos. Chaos engineering es una disciplina más amplia; el contrato ejecutable aquí es la evidencia de failover.

## Entorno de medición de referencia

Los artefactos versionados se generaron en Windows con Docker 29.10.1, Python 3.15.2, PostgreSQL 15.20, HAProxy 3.0.33 y nginx 1.27.5. Los tiempos variarán. El contrato de artefactos verifica la forma de la evidencia, no valores exactos en milisegundos.

## Relacionados

- Guía: <https://qapractices.com/es/documentation/failover-testing-guide/>
- English guide: <https://qapractices.com/documentation/failover-testing-guide/>

## Reproducción vs evidencia canónica

Por defecto la salida cae en `runs/<timestamp>/` en lugar de sobrescribir `evidence/` — la evidencia versionada es el registro canónico que el sitio cita, y la reproducción nunca la toca. Al terminar, el script imprime una comparación de la corrida nueva contra la evidencia canónica (igualdad byte a byte cuando el artefacto es determinista, campos clave cuando son datos de medición). Reescribir la evidencia canónica es una operación de mantenimiento y requiere el flag explícito `--write-canonical`.
