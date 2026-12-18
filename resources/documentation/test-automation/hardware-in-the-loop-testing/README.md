# HIL Testing Guide — Companion

Executable pytest harness for hardware-in-the-loop test automation: a deterministic fake rig you can run before the hardware exists, plus the fixture wiring that migrates to a real bench. Companion to the [HIL Testing Guide](https://qapractices.com/documentation/hardware-in-the-loop-testing/).

## Contents

| File | What it does |
| --- | --- |
| `plant.py` | MotorPlant — fixed-step (1 ms) deterministic plant model with fault injection |
| `firmware_model.py` | FirmwareModel — reference model of the controller's protection logic (overcurrent 50 A / 20 ms debounce, undervoltage, latched faults, auto-recovery) |
| `hil_rig.py` | HilRig abstraction — fake backend implemented, real backends are the migration point |
| `dut_interface.py` | DutInterface — read-only DUT view (motor_enabled, fault_code), CAN-shaped |
| `conftest.py` | The `rig` fixture — the only file whose wiring changes when you migrate to a real bench |
| `test_hil_motor.py` | 5 tests: overcurrent protection, normal operation, sensor drift, debounce discrimination, brownout |
| `verify_harness.py` | Replays the scenarios and validates them against the versioned reference run |
| `results/harness-results.json` | Reference run: deterministic simulated-time measurements (trip latency 27 ms, recovery 21 ms, brownout 5 ms) |
| `export_traces.py` | Replays the scenarios (plus the debounce-sabotage variant) and exports per-millisecond traces to `results/traces.json` |
| `generate_trace_charts.py` | Generates the SVG evidence charts from `results/traces.json` — byte-deterministic, every annotation computed from the data |
| `results/traces.json` | Versioned traces: overcurrent, spike with correct debounce, spike with sabotaged debounce — including the filtered current series |
| `results/hil-overcurrent-trace.svg` | Evidence chart embedded in the guide: the 27 ms trip, raw vs filtered current |
| `results/hil-debounce-discrimination.svg` | Evidence chart embedded in the guide: correct vs sabotaged debounce |
| `.github/workflows/hil-tests.yml` | Two CI layers: fake rig on every change (GitHub-hosted), real rig nightly (self-hosted) |

## Quick Start

```bash
pip install pytest
pytest test_hil_motor.py -v     # 5 passed — no hardware required
python verify_harness.py        # replays scenarios, fails on divergence
python export_traces.py         # exports results/traces.json
python generate_trace_charts.py # regenerates the SVG charts byte-identically
```

## What the fake rig simulates — and what it can't

The fake bench reproduces the *shape* of the signals your protection logic reacts to: first-order current dynamics, sensor drift, open circuits, brownouts, deterministic fault injection and measurable timing (the overcurrent trip takes exactly 27 ms of plant time: 7 ms for the filtered current to cross the 50 A threshold plus the 20 ms debounce). What it cannot reproduce: real electrical behavior (contact bounce, EMI, ADC noise), real firmware timing on the actual microcontroller, watchdog interactions, connector resistance, and anything your production firmware does that the reference model doesn't. You build and debug the *automation* here — the physics still belongs to the real rig.

## The discrimination case

`test_short_overcurrent_spike_does_not_trip` is the harness's built-in negative test: a 10 ms overcurrent spike must never latch a fault, and the test asserts on the recorded trace — not just final state — because the firmware auto-recovers and a transient trip would be invisible in the end state. Break the debounce logic in `firmware_model.py` (e.g. shorten it below the spike width) and this test fails exactly there. `verify_harness.py` adds a second layer: measured latencies must reproduce the reference run bit for bit.

## Migrating to a real rig

The tests don't change; the fixture wiring does. `HilRig` methods map onto ASAM XIL 3.0 concepts: model variables and stepped execution through the MAPort, fault injection through the EESPort, DUT signals through the ECUPort or a CAN interface. `hil.advance(ms)` becomes a wait on a real-time simulator. The full mapping table is in the guide.
