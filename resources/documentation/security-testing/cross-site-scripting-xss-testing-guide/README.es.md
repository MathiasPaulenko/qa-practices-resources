# Guía de Testing XSS — Scripts y Payloads Companion

> Recurso companion de [Guía de Testing XSS para QA: Contextos, CSP y CI](https://qapractices.com/es/documentation/cross-site-scripting-xss-testing-guide) en QAPractices.com.

Scripts, librería de payloads y workflow de CI para testear XSS reflected, stored y DOM-based con Python 3.12, OWASP ZAP 2.15 y dalfox 2.x.

## Requisitos

- Python 3.12+
- `requests` 2.32
- OWASP ZAP 2.15 (opcional, para scans automatizados)
- dalfox 2.x (opcional, para scanning por CLI)

## Setup

```bash
# Instalar dependencias de Python
pip install requests==2.32

# Opcional: instalar dalfox (requiere Go)
go install github.com/hahwul/dalfox/v2@latest

# Correr el probe de reflected XSS
python scripts/reflected_xss_probe.py --url https://staging.qa.local/search

# Correr el verificador de CSP
python scripts/csp_verifier.py --url https://staging.qa.local

# Correr dalfox contra un target
dalfox url "https://staging.qa.local/search?q=test" --blind https://xss-receiver.qa.local
```

## Harness local de pruebas

`harness/xss_harness.py` es un servidor mock solo con stdlib que les da a los probes algo real que discriminar: endpoints de reflexión con y sin escape, variantes de CSP estricta/permisiva/ausente y una página de laboratorio de inyección en atributos. Existe para que puedas ver a los probes fallar sobre código vulnerable antes de confiar en ellos en staging.

```bash
# Arranca el harness en 127.0.0.1:8123
python harness/xss_harness.py --port 8123

# Probe del endpoint defendido — sale con 0
python scripts/reflected_xss_probe.py --url http://127.0.0.1:8123/search-encoded

# Probe del endpoint vulnerable — sale con 1, esta es la señal que consume CI
python scripts/reflected_xss_probe.py --url http://127.0.0.1:8123/search-raw

# Ejecuta la suite de discriminación (10 tests, ambos lados del contrato)
pip install pytest==9.2
python -m pytest tests/ -q
```

Los vídeos embebidos en la guía se capturaron contra este harness. Reprodúcelos con `python tools/capture_terminal_evidence.py` y `python tools/capture_browser_evidence.py` (requieren Pillow 10, Playwright con Chromium y ffmpeg en el PATH); ambos scripts escriben su mp4 y manifiesto JSON en el checkout hermano de `qa-practices-web` y abortan si el comportamiento observado diverge de lo que la guía promete.

## Archivos

| Archivo | Propósito |
| --------- | ----------- |
| `scripts/reflected_xss_probe.py` | Script en Python para testear reflected XSS en un endpoint de búsqueda |
| `scripts/csp_verifier.py` | Verificar headers CSP y testear bloqueo de payloads |
| `scripts/stored_xss_probe.py` | Postear un payload y verificar que renderiza sin encoding al recuperarlo |
| `payloads/basic_probes.txt` | Payloads básicos de probe (alert, console.log) |
| `payloads/context_specific.txt` | Payloads específicos por contexto (HTML, JS, URL, DOM) |
| `payloads/filter_evasion.txt` | Payloads de evasión de filtros (nested tags, event handlers) |
| `.github/workflows/xss-regression.yml` | Workflow de CI para tests de regresión XSS |
| `harness/xss_harness.py` | Servidor local de pruebas con variantes de reflexión con/sin escape, endpoints CSP y el laboratorio de inyección en atributos |
| `tests/test_harness.py` | Suite de discriminación pytest — verifica que los probes pasan en endpoints defendidos y fallan en los vulnerables |
| `tools/capture_terminal_evidence.py` | Recaptura la reproducción de terminal de los probes (mp4 + manifiesto con timestamps) embebida en la guía |
| `tools/capture_browser_evidence.py` | Recaptura la evidencia de navegador del breakout en atributos (Playwright + ffmpeg) |

## Librería de Payloads

El directorio `payloads/` contiene listas reutilizables organizadas por contexto:

- `basic_probes.txt` — payloads seguros y observables para confirmar ejecución
- `context_specific.txt` — payloads para contextos HTML, JavaScript, URL y DOM
- `filter_evasion.txt` — payloads para bypass de filtros comunes (nested tags, case variations, double encoding)

## Licencia

MIT — libre de usar, modificar y distribuir. Nunca testees XSS contra sistemas que no te pertenecen o para los que no tengas autorización explícita.
