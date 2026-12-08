# Automatización de Pruebas Asistida por IA — Companion

Archivos companion para la [Automatización de Pruebas Asistida por IA](https://qapractices.com/es/documentation/ai-assisted-test-automation).

## Archivos

| Archivo | Propósito |
| --- | --- |
| `src/self_healing.py` | Patrón de localizador con alternativas: intenta el selector principal y luego opciones estables en orden, con un callback opcional de auditoría. |
| `tests/test_self_healing.py` | Suite pytest que verifica la lógica de reparación con un driver falso — sin navegador. |

## Requisitos

- Python 3.10+
- selenium 4.x
- pytest 8.3 o superior dentro de la serie 8.x

## Uso

1. Instala las dependencias: `pip install -r requirements.txt`.
2. Corre `pytest tests/ -v` — el driver falso ejercita el selector principal, el orden de las alternativas y el caso donde todo falla.
3. En una suite real, reemplaza `FakeDriver` por tu instancia de WebDriver y pasa `log=` para que cada alternativa llegue a una cola de revisión.

## Integración en CI

```yaml
- run: pip install -r requirements.txt && pytest tests/ -v --tb=short
```
