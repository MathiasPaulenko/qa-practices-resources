# Checklist de Testing Bluetooth & BLE — Companion

Recurso companion de la [Checklist de Testing Bluetooth & BLE](https://qapractices.com/es/checklists/bluetooth-ble-testing-checklist/).

## Contenido

- `ble_harness.py` — harness de pruebas BLE sin hardware, construido sobre [bumble](https://github.com/google/bumble), el stack Bluetooth en Python de Google. Dos controladores virtuales comparten un `LocalLink`: uno actúa como el periférico bajo prueba (advertiser + servidor GATT) y el otro como central (driver de test). El harness recorre de punta a punta los escenarios centrales de la checklist — discovery, conexión, negociación de MTU ATT, throughput de notificaciones, latencia de lectura/escritura, pairing LE Secure Connections con bonding y ciclos de desconexión/reconexión — y escribe un artefacto JSON versionado con todas las mediciones.
- `tests/test_ble_harness.py` — subconjunto ejecutable de la checklist: descubribilidad del advertiser, establecimiento de conexión, discovery de servicios y características GATT, negociación de MTU fuera del default de 23 bytes, escalado de throughput con MTU, cifrado de pairing y almacenamiento de claves de bonding, reconexión con bonding y round trip de escritura.
- `throughput-results.json` — artefacto baseline capturado (schema v1) de una corrida de referencia, para que las corridas de CI puedan comparar números contra un baseline commiteado en lugar de hardcodear valores absolutos.
- `generate-evidence-charts.py` — regenera los charts de evidencia de throughput-vs-MTU (`ble-throughput-mtu-scaling.svg` desktop, `-mobile.svg` pantallas chicas) desde el artefacto de forma determinista: mismo artefacto, SVGs byte-idénticos. Estos son los charts embebidos en el artículo.

## Requisitos

- Python 3.10+, `pip install -r requirements.txt`

## Uso

Ejecutar el harness de medición y generar el artefacto JSON:

```bash
python ble_harness.py --duration 2 --json-out throughput-results.json
```

Ejecutar el subconjunto ejecutable de la checklist:

```bash
pytest tests/ -q
```

Salida esperada: `8 passed`.

Regenerar los charts de evidencia después de refrescar el artefacto baseline:

```bash
python generate-evidence-charts.py
```

## Qué significan los números (y qué no)

El enlace virtual no tiene degradación de RF: ni interferencia, ni atenuación, ni retransmisiones. Lo que se mide aquí es el costo del stack de protocolo — amortización del header ATT, efectos de la negociación de MTU, tiempos de los procedimientos de pairing y conexión — que es exactamente lo que hace útil al harness como puerta de regresión en CI. En la corrida de referencia, el throughput de notificaciones escala de ~2,3 Mbps con el MTU default de 23 bytes a ~8,7 Mbps con MTU 517, solo porque el header ATT de 3 bytes se amortiza sobre un payload mayor. En radios reales los números absolutos son menores y la varianza mayor, pero la relación de escalado es la misma que validás primero con este harness.

Hay otro límite de emulación: los dispositivos virtuales nunca reinician dentro de una corrida, así que el test de reconexión bonded ejercita el camino de reutilización de claves pero no puede distinguir claves bonded de claves de sesión — en memoria viven igual. Lo que sí verifica el test de pairing es que el bonding fue *negociado* (ambos lados lo pidieron en el intercambio SMP), que es la aserción que un peripheral real falla cuando su configuración de seguridad está mal. Si las claves sobreviven un power cycle es un test de hardware según la checklist.

Los presupuestos de radiofrecuencia — alcance, resiliencia a interferencia, consumo, coexistencia con Wi-Fi — necesitan hardware físico según la checklist; ningún emulador reemplaza un analizador de espectro o un perfilador de consumo.

## Relacionados

- Artículo EN: https://qapractices.com/checklists/bluetooth-ble-testing-checklist/
- Artículo ES: https://qapractices.com/es/checklists/bluetooth-ble-testing-checklist/
