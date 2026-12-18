# Guía de Testing HIL — Companion

Harness de pytest ejecutable para automatización de testing hardware-in-the-loop: un fake rig determinista que corre antes de que exista el hardware, más el cableado de fixtures que migra a un bench real. Companion de la [Guía de Testing HIL](https://qapractices.com/es/documentation/hardware-in-the-loop-testing/).

## Contenido

| Archivo | Qué hace |
| --- | --- |
| `plant.py` | MotorPlant — modelo de planta determinista de paso fijo (1 ms) con inyección de fallas |
| `firmware_model.py` | FirmwareModel — modelo de referencia de la lógica de protección del controlador (sobrecorriente 50 A / debounce de 20 ms, subtensión, fallas latchadas, autorrecuperación) |
| `hil_rig.py` | Abstracción HilRig — backend fake implementado, los backends reales son el punto de migración |
| `dut_interface.py` | DutInterface — vista de solo lectura del DUT (motor_enabled, fault_code), con forma de CAN |
| `conftest.py` | El fixture `rig` — el único archivo cuyo cableado cambia al migrar a un bench real |
| `test_hil_motor.py` | 5 tests: protección de sobrecorriente, operación normal, drift de sensor, discriminación del debounce, brownout |
| `verify_harness.py` | Reejecuta los escenarios y los valida contra la corrida de referencia versionada |
| `results/harness-results.json` | Corrida de referencia: medidas deterministas en tiempo simulado (latencia de trip 27 ms, recuperación 21 ms, brownout 5 ms) |
| `export_traces.py` | Reejecuta los escenarios (más la variante de debounce saboteado) y exporta trazas milisegundo a milisegundo a `results/traces.json` |
| `generate_trace_charts.py` | Genera los charts SVG de evidencia desde `results/traces.json` — byte-determinista, cada anotación calculada desde los datos |
| `results/traces.json` | Trazas versionadas: sobrecorriente, pico con debounce correcto, pico con debounce saboteado — incluyendo la serie de corriente filtrada |
| `results/hil-overcurrent-trace.svg` | Chart de evidencia embebido en la guía: el trip de 27 ms, corriente cruda vs filtrada |
| `results/hil-debounce-discrimination.svg` | Chart de evidencia embebido en la guía: debounce correcto vs saboteado |
| `.github/workflows/hil-tests.yml` | Dos capas de CI: fake rig en cada cambio (GitHub-hosted), rig real nocturno (self-hosted) |

## Inicio rápido

```bash
pip install pytest
pytest test_hil_motor.py -v     # 5 passed — sin hardware
python verify_harness.py        # reejecuta los escenarios, falla si divergen
python export_traces.py         # exporta results/traces.json
python generate_trace_charts.py # regenera los charts SVG byte-idénticos
```

## Qué simula el fake rig — y qué no

El bench fake reproduce la *forma* de las señales a las que reacciona tu lógica de protección: dinámica de corriente de primer orden, drift de sensores, circuitos abiertos, brownouts, inyección de fallas determinista y timing medible (el trip de sobrecorriente tarda exactamente 27 ms de tiempo de planta: 7 ms para que la corriente filtrada cruce el umbral de 50 A más el debounce de 20 ms). Lo que no puede reproducir: comportamiento eléctrico real (rebote de contactos, EMI, ruido de ADC), timing real del firmware en el microcontrolador, interacciones con el watchdog, resistencia de conectores y cualquier cosa que tu firmware de producción haga y el modelo de referencia no. Aquí construyes y depuras la *automatización* — la física sigue perteneciendo al rig real.

## El caso de discriminación

`test_short_overcurrent_spike_does_not_trip` es el test negativo incorporado del harness: un pico de sobrecorriente de 10 ms nunca debe latchar una falla, y el test aserta sobre la traza grabada — no solo sobre el estado final — porque el firmware se autorrecupera y un trip transitorio sería invisible al final. Rompe la lógica del debounce en `firmware_model.py` (por ejemplo, acórtala por debajo del ancho del pico) y este test falla exactamente ahí. `verify_harness.py` añade una segunda capa: las latencias medidas deben reproducir la corrida de referencia bit a bit.

## Migración a un rig real

Los tests no cambian; el cableado del fixture sí. Los métodos de `HilRig` mapean a conceptos de ASAM XIL 3.0: variables de modelo y ejecución paso a paso por el MAPort, inyección de fallas por el EESPort, señales del DUT por el ECUPort o una interfaz CAN. `hil.advance(ms)` se convierte en una espera en un simulador de tiempo real. La tabla de mapeo completa está en la guía.
