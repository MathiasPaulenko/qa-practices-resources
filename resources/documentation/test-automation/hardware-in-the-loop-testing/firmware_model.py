"""FirmwareModel — reference model of the motor controller's protection logic.

On a real HIL bench the DUT is physical hardware running production firmware.
In the fake rig it is this in-process model implementing the same protection
contract the tests assert against:

- Overcurrent: filtered phase current above 50 A sustained for 20 ms trips
  the protection, disables the motor and latches fault code 0x05.
- Undervoltage: supply below 70% of nominal (33.6 V) sustained for 5 ms
  disables the motor and latches fault code 0x03.
- Faults are latched. The controller re-enables automatically once the
  triggering condition has been absent for 10 consecutive ms — a common
  bench-firmware recovery policy.

The 20 ms debounce is deliberate: brief inrush spikes must not trip the
protection. test_short_overcurrent_spike_does_not_trip is the harness's
discrimination case — if the debounce logic breaks, that test fails.
"""

from collections import deque

OVERCURRENT_THRESHOLD_A = 50.0
OVERCURRENT_DEBOUNCE_MS = 20
UNDERVOLTAGE_THRESHOLD_V = 33.6
UNDERVOLTAGE_DEBOUNCE_MS = 5
FILTER_WINDOW_MS = 10
RECOVERY_CLEAN_MS = 10

FAULT_NONE = 0x00
FAULT_UNDERVOLTAGE = 0x03
FAULT_OVERCURRENT = 0x05


class FirmwareModel:
    """Fixed-step model of the controller firmware protection routine."""

    def __init__(self):
        self.motor_enabled = True
        self.fault_code = FAULT_NONE
        self._filter = deque(maxlen=FILTER_WINDOW_MS)
        self._overcurrent_ms = 0
        self._undervoltage_ms = 0
        self._clean_ms = 0

    def reset(self):
        self.motor_enabled = True
        self.fault_code = FAULT_NONE
        self._filter.clear()
        self._overcurrent_ms = 0
        self._undervoltage_ms = 0
        self._clean_ms = 0

    def step(self, sensed_current_a: float, supply_v: float):
        """Run one control cycle (1 ms of simulated time)."""
        self._filter.append(sensed_current_a)
        filtered = sum(self._filter) / len(self._filter)

        if filtered > OVERCURRENT_THRESHOLD_A:
            self._overcurrent_ms += 1
        else:
            self._overcurrent_ms = 0

        if supply_v < UNDERVOLTAGE_THRESHOLD_V:
            self._undervoltage_ms += 1
        else:
            self._undervoltage_ms = 0

        if self.fault_code == FAULT_NONE:
            if self._overcurrent_ms >= OVERCURRENT_DEBOUNCE_MS:
                self._trip(FAULT_OVERCURRENT)
            elif self._undervoltage_ms >= UNDERVOLTAGE_DEBOUNCE_MS:
                self._trip(FAULT_UNDERVOLTAGE)
        else:
            fault_present = (
                self._overcurrent_ms >= OVERCURRENT_DEBOUNCE_MS
                or self._undervoltage_ms >= UNDERVOLTAGE_DEBOUNCE_MS
            )
            if fault_present:
                self._clean_ms = 0
            else:
                self._clean_ms += 1
                if self._clean_ms >= RECOVERY_CLEAN_MS:
                    self.fault_code = FAULT_NONE
                    self.motor_enabled = True
                    self._clean_ms = 0

    def _trip(self, fault_code: int):
        self.fault_code = fault_code
        self.motor_enabled = False
        self._clean_ms = 0
