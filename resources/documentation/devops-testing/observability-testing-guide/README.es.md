# Guía de Testing de Observabilidad — Kit companion

Ejemplos ejecutables para la [Guía de Testing de Observabilidad](https://qapractices.com/es/documentation/observability-testing-guide/). El kit valida logs estructurados, reglas de alerta de Prometheus, propagación de trazas W3C, un pipeline de OpenTelemetry Collector y una exportación de dashboard de Grafana.

## Archivos

| Archivo | Propósito |
|---|---|
| `validate_structured_logs.py` | Validador en Python 3.12 para logs JSON Lines: campos obligatorios, niveles, timestamps con zona horaria y formato de ID de traza. |
| `sample-valid-log.jsonl` | Muestra pequeña de logs que debería pasar el validador. |
| `sample-invalid-log.jsonl` | Muestra pequeña de logs que debería fallar con errores útiles. |
| `checkout-alerts.yml` | Regla de alerta de Prometheus 3.16 para un ejercicio de tasa de errores de checkout. |
| `checkout-alerts.test.yml` | Entrada de `promtool test rules` con aserciones de disparo y silencio. |
| `trace_probe.py` | Envía un header W3C `traceparent` y consulta Jaeger 2.23 por el mismo ID de traza. |
| `otel-collector.yaml` | Pipeline de OpenTelemetry Collector 0.166 para trazas y métricas OTLP. |
| `validate_dashboard.py` | Smoke test estructural para JSON exportado de un dashboard de Grafana. |
| `checkout-dashboard.json` | Ejemplo de dashboard de Grafana que usa una variable `$service`. |

## Requisitos

- Python 3.12 para los dos validadores y la sonda de trazas. Solo usan la biblioteca estándar.
- `promtool` de Prometheus 3.16 para las pruebas de reglas de alerta.
- `otelcol-contrib` de OpenTelemetry Collector 0.166 para validar el collector.
- API de Jaeger 2.23 para la consulta de trazas.
- Un servicio de staging que acepte el header `traceparent` para la prueba de propagación de punta a punta.

## Uso

Valida las muestras de logs:

```bash
python validate_structured_logs.py sample-valid-log.jsonl
python validate_structured_logs.py sample-invalid-log.jsonl
```

El segundo comando debería terminar con estado distinto de cero. Ese fallo es intencional: demuestra que el validador detecta telemetría malformada.

Prueba la regla de alerta de Prometheus:

```bash
promtool test rules checkout-alerts.test.yml
```

Valida la configuración del collector sin iniciar listeners:

```bash
OTLP_BACKEND_ENDPOINT=https://otlp.staging.qapractices.com \
OTLP_BACKEND_TOKEN=placeholder-for-validation \
otelcol-contrib validate --config otel-collector.yaml
```

Ejecuta la sonda de trazas contra staging y una API de Jaeger local o redirigida por port-forward:

```bash
TARGET_URL=https://staging.qapractices.com/api/health \
JAEGER_API=http://localhost:16686 \
python trace_probe.py
```

Valida la estructura del dashboard:

```bash
python validate_dashboard.py checkout-dashboard.json
```

## Seguridad

Usa un namespace de staging y datos sintéticos. No apuntes el exporter del collector a un backend de producción durante la validación ni exportes logs de producción que puedan contener datos de clientes.
