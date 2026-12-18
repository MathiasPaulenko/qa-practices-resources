"""MotorPlant — deterministic discrete-time plant model for the fake HIL rig.

Simulates a DC motor phase current with fixed-step integration (1 ms steps),
the way a real-time simulator would solve the plant on a rig. All state
transitions are deterministic: same inputs always produce the same outputs,
which is what makes the harness reproducible in CI without hardware.

This is a teaching model, not a physical one. It reproduces the *shape* of
the signals a firmware protection routine reacts to — first-order current
dynamics, sensor drift, open circuits, brownouts — not the physics of a
real motor.
"""

import math

STEP_MS = 1.0
NOMINAL_SUPPLY_V = 48.0
BROWNOUT_SUPPLY_V = 28.8
SHORT_CIRCUIT_CURRENT_A = 80.0

# Fault names supported by the fake rig. The migration table in the guide
# maps these to EESPort concepts on a real bench.
FAULT_PHASE_SHORT_TO_GROUND = "phase_current_short_to_ground"
FAULT_SENSOR_DRIFT_5PC = "current_sensor_drift_5pc"
FAULT_SENSOR_OPEN_CIRCUIT = "current_sensor_open_circuit"
FAULT_BROWNOUT = "supply_brownout"

SUPPORTED_FAULTS = {
    FAULT_PHASE_SHORT_TO_GROUND,
    FAULT_SENSOR_DRIFT_5PC,
    FAULT_SENSOR_OPEN_CIRCUIT,
    FAULT_BROWNOUT,
}


class MotorPlant:
    """Fixed-step motor phase current plant with fault injection."""

    def __init__(self):
        self.time_ms = 0.0
        self.actual_current_a = 0.0
        self.commanded_current_a = 0.0
        self.supply_v = NOMINAL_SUPPLY_V
        self.active_faults = set()

    def reset(self):
        """Return the plant to its power-on state."""
        self.time_ms = 0.0
        self.actual_current_a = 0.0
        self.commanded_current_a = 0.0
        self.supply_v = NOMINAL_SUPPLY_V
        self.active_faults.clear()

    def set_commanded_current(self, amps: float):
        """Operator setpoint: what the test asks the controller to drive."""
        self.commanded_current_a = amps

    def inject_fault(self, fault_name: str):
        if fault_name not in SUPPORTED_FAULTS:
            raise ValueError(
                f"Unknown fault {fault_name!r}. Supported: {sorted(SUPPORTED_FAULTS)}"
            )
        self.active_faults.add(fault_name)
        if fault_name == FAULT_BROWNOUT:
            self.supply_v = BROWNOUT_SUPPLY_V

    def clear_faults(self):
        self.active_faults.clear()
        self.supply_v = NOMINAL_SUPPLY_V

    def step(self, motor_enabled: bool):
        """Advance the plant one fixed step (1 ms of simulated time)."""
        if FAULT_PHASE_SHORT_TO_GROUND in self.active_faults:
            # A phase short bypasses the controller: current shoots toward
            # the short-circuit limit with a fast time constant, regardless
            # of what the firmware commands.
            setpoint = SHORT_CIRCUIT_CURRENT_A
            alpha = 1.0 - math.exp(-STEP_MS / 2.0)
        elif motor_enabled:
            # First-order current loop, tau = 15 ms.
            setpoint = self.commanded_current_a
            alpha = 1.0 - math.exp(-STEP_MS / 15.0)
        else:
            setpoint = 0.0
            alpha = 1.0 - math.exp(-STEP_MS / 15.0)

        self.actual_current_a += (setpoint - self.actual_current_a) * alpha
        self.time_ms += STEP_MS

    def sensor_reading(self) -> float:
        """What the firmware's ADC would see, after sensor faults."""
        if FAULT_SENSOR_OPEN_CIRCUIT in self.active_faults:
            return 0.0
        reading = self.actual_current_a
        if FAULT_SENSOR_DRIFT_5PC in self.active_faults:
            reading *= 1.05
        return reading
