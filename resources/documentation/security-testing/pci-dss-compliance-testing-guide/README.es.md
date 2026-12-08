# Testing de Compliance PCI DSS — Kit de Controles Ejecutable

Companion de la [Guía de Testing de Compliance PCI DSS v4.0.1](https://qapractices.com/es/documentation/pci-dss-compliance-testing-guide/) en QAPractices. Son chequeos previos de QA para ejecutar antes del análisis ASV, del penetration test y de la visita del QSA. Cada corrida produce evidencia fechada para la carpeta de auditoría.

## Qué contiene

| Control | Req PCI DSS v4.0.1 | Script |
|---|---|---|
| Barrido PAN: encuentra números de tarjeta válidos (Luhn) filtrados en logs, respuestas y dumps | 3 | `controls/pan_sweep.py` |
| Chequeo TLS: versión negociada, ciphers débiles, cadena de certificado y vigencia | 4 | `controls/tls_check.py` |
| Chequeo previo de segmentación: verifica si un segmento fuera de alcance alcanza puertos del CDE | 11.4.5 | `controls/segmentation_check.py` |
| Paquete de evidencia: ejecuta los chequeos y escribe `evidence/evidence-YYYYMMDD.json` | evidencia de soporte | `runner.py` |

Los chequeos usan solo la biblioteca estándar de Python, así pueden ejecutarse en un jump host restringido. `pytest` y `PyYAML` se necesitan para los tests y el runner con configuración.

## Inicio rápido

```bash
pip install -r requirements.txt

# Apunta el barrido PAN a logs exportados o dumps de base
python -m controls.pan_sweep sample_logs/

# Sondea un endpoint que toca el CDE (reemplaza con tu host)
python -m controls.tls_check staging-cde.internal 443

# Ejecuta desde un segmento fuera de alcance: ningún puerto debe responder
python -m controls.segmentation_check cde-app-01.internal
```

La sonda TLS valida la cadena con el trust store disponible para Python. Si el CDE usa una CA interna, instálala primero en el trust store del host; si no, el chequeo reportará correctamente una falla de validación de certificado.

## Paquete de evidencia

Edita `controls.yaml` con tus targets reales y después:

```bash
python runner.py --config controls.yaml
```

El resultado queda en `evidence/evidence-YYYYMMDD.json`: un archivo fechado por corrida, con pass/fail por control y el detalle que un evaluador puede muestrear. Ejecutarlo la semana anterior a cada análisis ASV trimestral y antes de la evaluación anual.

## Tests

```bash
pytest tests/ -v
```

La suite cubre el validador Luhn, detección de PAN frente a falsos positivos, reglas pass/fail de TLS (protocolo débil, cipher débil, validación de certificado y fallo de conexión) y segmentación contra puertos reales de localhost. No hace falta un CDE vivo.

## Qué no hace este kit

- **No** reemplaza el análisis ASV trimestral. Los análisis externos deben venir de un Approved Scanning Vendor del PCI SSC.
- **No** reemplaza el penetration test anual.
- **No** satisface el requisito 11.4.5 por sí solo. El script de segmentación es solo evidencia previa; el test formal necesita metodología, cobertura, testers calificados, independencia organizacional y retesting.
- No implementa inventario de scripts ni detección de manipulación de páginas de pago para los requisitos 6.4.3 y 11.6.1. Guarda esos artefactos por separado en el paquete de evidencia.
- No audita acceso físico (requisito 9) ni artefactos de política (requisito 12).
