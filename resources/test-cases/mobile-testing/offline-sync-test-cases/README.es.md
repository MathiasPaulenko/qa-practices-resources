# Casos de Prueba de Sincronización Offline

Laboratorio complementario de [Casos de Prueba de Sincronización Offline](https://qapractices.com/es/test-cases/offline-sync-test-cases/).

Este fixture modela una cola de mutaciones offline-first en SQLite. Es pequeño a propósito: permite probar orden de replay, idempotencia, detección de conflictos y sincronización parcial sin depender de una device farm ni de un emulador de red.

## Qué cubre

- escrituras offline que sobreviven al reinicio de la app
- replay FIFO tras recuperar conectividad
- manejo idempotente de reintentos duplicados
- detección de conflictos cuando el servidor avanza durante el offline
- fallos transitorios y reintento sin reordenar la cola
- comportamiento de lote parcial tras la primera mutación fallida
- rechazo de payloads demasiado grandes antes de encolarlos
- expiración de token sin perder mutaciones pendientes
- desfase de reloj que no decide el orden de escritura
- conflictos entre dos dispositivos sin sobrescritura silenciosa

## Requisitos

- Python 3.12+ (verificado localmente con Python 3.15.2)
- pytest 9.2.0

Instala dependencias:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Ejecuta los casos:

```bash
pytest tests/ -q
```

Los nombres de test corresponden a los casos `TC-SYNC-*` del artículo. El fixture usa solo la biblioteca estándar de Python en runtime; pytest es la única dependencia de pruebas.

## Contrato usado por las pruebas

| Elemento | Valor |
|---|---|
| Cola duradera | tabla SQLite en orden FIFO |
| Idempotencia | clave única generada por el cliente |
| Regla de conflicto | la versión del servidor debe coincidir con la versión base del cliente |
| Fallo transitorio | detiene el lote para preservar el orden |
| Token expirado | conserva las mutaciones pendientes |
| Presupuesto de payload | 2.048 bytes por defecto |

Este laboratorio no sustituye las pruebas en dispositivo. Sirve para fijar el contrato de sincronización; después valida radio, cierre de app y ejecución en segundo plano en dispositivos Android e iOS reales.
