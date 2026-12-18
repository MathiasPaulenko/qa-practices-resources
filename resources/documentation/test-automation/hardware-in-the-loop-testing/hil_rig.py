"""HilRig — abstraction for a HIL test rig, with a working fake backend.

`fake://motor-bench` is a complete in-process bench: a deterministic
fixed-step plant model (plant.py) plus a reference model of the controller
firmware's protection logic (firmware_model.py). The harness runs anywhere
— a laptop, a GitHub-hosted runner — with zero hardware.

Any other URL scheme (dspace://, ni-pxi://, opal-rt://) raises
NotImplementedError: that is the migration point. On a real bench the same
interface is implemented over ASAM XIL 3.0 — model variables through the
MAPort, fault injection through the EESPort — or the vendor's native API.
The tests do not change; only the fixture wiring does.

Key design decision: tests never sleep wall-clock time. They call
advance(ms), which steps the plant in simulated time. On a real-time
simulator the plant advances by itself and advance() becomes a wait — the
test API stays identical in both worlds.
"""

import os

from plant import MotorPlant, STEP_MS
from firmware_model import FirmwareModel
from dut_interface import DutInterface


class HilRig:
    """Wraps the bench: real-time simulator, signal conditioning and DUT view."""

    def __init__(self, simulator: str = None):
        self.simulator_url = simulator or os.environ.get(
            "HIL_SIMULATOR_URL", "fake://motor-bench"
        )
        if not self.simulator_url.startswith("fake://"):
            raise NotImplementedError(
                f"No backend for {self.simulator_url!r} in this reference harness. "
                "Only fake:// is implemented — that is the point of the companion: "
                "you build and debug the automation before the rig exists. "
                "See the migration table in the guide for mapping this interface "
                "onto ASAM XIL 3.0 ports (MAPort, EESPort, ECUPort)."
            )
        self._plant = MotorPlant()
        self._firmware = FirmwareModel()
        self._connected = False
        self._trace = []

    def connect(self):
        self._plant.reset()
        self._firmware.reset()
        self._trace = []
        self._connected = True

    def dut_interface(self, node_id: int = 0x12) -> DutInterface:
        """Return a bound view onto the DUT, as if read over CAN."""
        return DutInterface(self._firmware, node_id=node_id)

    def set_motor_current(self, current: float):
        """Operator setpoint: what the test asks the controller to drive, in amps."""
        if not self._connected:
            raise RuntimeError("Rig not connected")
        self._plant.set_commanded_current(current)

    def inject_fault(self, fault_name: str):
        """Inject an electrical fault. Maps to EESPort on a real bench."""
        if not self._connected:
            raise RuntimeError("Rig not connected")
        self._plant.inject_fault(fault_name)

    def clear_faults(self):
        self._plant.clear_faults()

    def reset_faults(self):
        self.clear_faults()

    def advance(self, ms: int):
        """Advance simulated time, in whole milliseconds.

        On the fake rig this steps the solver deterministically. On a real
        bench the plant runs in real time and this becomes a wait — the XIL
        MAPort supports pausing and stepwise execution for exactly this kind
        of deterministic replay.
        """
        if not self._connected:
            raise RuntimeError("Rig not connected")
        steps = int(ms / STEP_MS)
        for _ in range(steps):
            self._plant.step(self._firmware.motor_enabled)
            self._firmware.step(
                self._plant.sensor_reading(), self._plant.supply_v
            )
            self._trace.append(
                (
                    self._plant.time_ms,
                    self._plant.actual_current_a,
                    self._plant.sensor_reading(),
                    self._firmware.motor_enabled,
                    self._firmware.fault_code,
                )
            )

    @property
    def trace(self):
        """Recorded (t_ms, actual_a, sensed_a, motor_enabled, fault_code) rows."""
        return list(self._trace)

    def health_check(self) -> bool:
        return self._connected

    def shutdown(self):
        if self._connected:
            self._plant.clear_faults()
            self._connected = False
