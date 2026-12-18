"""verify_harness.py — replay the harness scenarios and validate them against
the versioned reference run in results/harness-results.json.

The fake rig is deterministic (fixed-step simulated time, no wall clock, no
noise), so every measurement in the reference file must reproduce exactly.
If the firmware model or the plant changes behavior — say the debounce is
shortened or the filter window is dropped — the measured latencies diverge
and this script exits non-zero. That is the harness's discrimination hook:
there is always something concrete to break.

Usage: python verify_harness.py
"""

import json
import sys

from hil_rig import HilRig

RESULTS_FILE = "results/harness-results.json"


def replay_overcurrent():
    hil = HilRig(simulator="fake://motor-bench")
    hil.connect()
    hil.set_motor_current(10.0)
    hil.advance(100)
    hil.inject_fault("phase_current_short_to_ground")
    hil.advance(50)
    trip_rows = [t for (t, a, s, en, fc) in hil.trace if fc == 0x05]
    trip_ms = int(trip_rows[0] - 100) if trip_rows else None
    hil.clear_faults()
    pre = hil.trace[-1][0]
    hil.advance(150)
    recovery = [t for (t, a, s, en, fc) in hil.trace if t > pre and en]
    recovery_ms = int(recovery[0] - pre) if recovery else None
    hil.shutdown()
    return {"trip_latency_ms": trip_ms, "recovery_ms": recovery_ms}


def replay_spike():
    hil = HilRig(simulator="fake://motor-bench")
    hil.connect()
    hil.set_motor_current(10.0)
    hil.advance(100)
    start = len(hil.trace)
    hil.inject_fault("phase_current_short_to_ground")
    hil.advance(10)
    hil.clear_faults()
    hil.advance(100)
    tripped = any(fc != 0x00 for (_, _, _, _, fc) in hil.trace[start:])
    hil.shutdown()
    return {"fault_ever_latched": tripped}


def replay_brownout():
    hil = HilRig(simulator="fake://motor-bench")
    hil.connect()
    hil.set_motor_current(10.0)
    hil.advance(100)
    hil.inject_fault("supply_brownout")
    hil.advance(30)
    uv = [t for (t, a, s, en, fc) in hil.trace if fc == 0x03]
    hil.shutdown()
    return {"trip_latency_ms": int(uv[0] - 100) if uv else None}


def main():
    with open(RESULTS_FILE, encoding="utf-8") as f:
        reference = json.load(f)

    measured = {
        "overcurrent_short_to_ground": replay_overcurrent(),
        "short_spike_within_debounce": replay_spike(),
        "supply_brownout": replay_brownout(),
    }

    failures = []
    for scenario, expected in reference["scenarios"].items():
        got = measured[scenario]
        for key, want in expected.items():
            if got.get(key) != want:
                failures.append(
                    f"{scenario}.{key}: expected {want!r}, got {got.get(key)!r}"
                )

    if failures:
        print("HARNESS VERIFICATION FAILED — the bench diverges from the reference run:")
        for failure in failures:
            print(f"  {failure}")
        sys.exit(1)

    print("Harness verification passed — all scenarios reproduce the reference run:")
    for scenario, values in measured.items():
        print(f"  {scenario}: {values}")


if __name__ == "__main__":
    main()
