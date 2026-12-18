"""Export deterministic scenario traces to results/traces.json.

Replays the exact scenarios the pytest suite runs — same HilRig API calls,
same advance() steps — plus the debounce-sabotage variant that demonstrates
why the spike test discriminates. The output is pure simulated plant time:
no wall-clock, no machine-dependent data, byte-identical on any computer.

generate_trace_charts.py turns this JSON into the SVG evidence charts the
guide embeds. If the plant or firmware models ever drift, the traces change
and the charts change with them — the evidence cannot silently rot.
"""

import json
from pathlib import Path

import firmware_model
from collections import deque

from hil_rig import HilRig

RESULTS = Path(__file__).parent / "results"


def run_overcurrent() -> list:
    """Mirror test_overcurrent_protection step for step."""
    hil = HilRig()
    hil.connect()
    hil.set_motor_current(10.0)
    hil.advance(100)
    hil.inject_fault("phase_current_short_to_ground")
    hil.advance(50)
    hil.clear_faults()
    hil.advance(150)
    trace = hil.trace
    hil.shutdown()
    return trace


def run_spike(debounce_ms: float) -> list:
    """Mirror test_short_overcurrent_spike_does_not_trip, with a tunable debounce."""
    original = firmware_model.OVERCURRENT_DEBOUNCE_MS
    firmware_model.OVERCURRENT_DEBOUNCE_MS = debounce_ms
    try:
        hil = HilRig()
        hil.connect()
        hil.set_motor_current(10.0)
        hil.advance(100)
        hil.inject_fault("phase_current_short_to_ground")
        hil.advance(10)
        hil.clear_faults()
        hil.advance(100)
        trace = hil.trace
        hil.shutdown()
    finally:
        firmware_model.OVERCURRENT_DEBOUNCE_MS = original
    return trace


def serialize(trace: list) -> list:
    # The filtered series is what the protection logic actually reacts to:
    # the firmware's 10 ms moving average over the sensed current, derived
    # here with the same FILTER_WINDOW_MS constant the model uses.
    window = deque(maxlen=firmware_model.FILTER_WINDOW_MS)
    rows = []
    for (t, actual, sensed, enabled, fc) in trace:
        window.append(sensed)
        rows.append(
            {
                "tMs": int(t),
                "actualA": round(actual, 4),
                "sensedA": round(sensed, 4),
                "filteredA": round(sum(window) / len(window), 4),
                "motorEnabled": bool(enabled),
                "faultCode": fc,
            }
        )
    return rows


def main() -> None:
    data = {
        "methodology": (
            "Deterministic replay of the pytest scenarios through the same "
            "HilRig API. All times are simulated plant milliseconds (fixed "
            "1 ms steps). The sabotaged variant sets OVERCURRENT_DEBOUNCE_MS "
            "to 5 ms to demonstrate why the spike test discriminates."
        ),
        "scenarios": {
            "overcurrent": {
                "description": "Phase short-to-ground injected at t=100 ms, cleared at t=150 ms",
                "trace": serialize(run_overcurrent()),
            },
            "spike_correct_debounce": {
                "description": "10 ms spike with the correct 20 ms debounce — no fault ever latches",
                "debounceMs": 20,
                "trace": serialize(run_spike(20)),
            },
            "spike_sabotaged_debounce": {
                "description": "Same 10 ms spike with the debounce sabotaged to 5 ms — fault 0x05 latches",
                "debounceMs": 5,
                "trace": serialize(run_spike(5)),
            },
        },
    }
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / "traces.json"
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    # Sanity: the exported data must reproduce the versioned measurements.
    oc = data["scenarios"]["overcurrent"]["trace"]
    trip = next(r["tMs"] for r in oc if r["faultCode"] != 0)
    assert trip - 100 == 27, f"overcurrent trip latency drifted: {trip - 100} ms"
    correct = data["scenarios"]["spike_correct_debounce"]["trace"]
    assert not any(r["faultCode"] != 0 for r in correct), "correct debounce must never latch"
    sabotaged = data["scenarios"]["spike_sabotaged_debounce"]["trace"]
    assert any(r["faultCode"] != 0 for r in sabotaged), "sabotaged debounce must latch"
    print(f"traces.json written: overcurrent trips at t={trip} ms (27 ms after injection),")
    print("spike never latches with 20 ms debounce, latches with 5 ms — as expected")


if __name__ == "__main__":
    main()
