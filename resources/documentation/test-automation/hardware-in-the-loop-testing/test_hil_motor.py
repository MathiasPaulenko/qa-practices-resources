"""HIL tests for the motor controller protection logic.

These run today against the fake rig — no hardware required. Every test
advances simulated time with hil.advance(ms); nothing depends on wall
clock, so results are deterministic in CI.
"""

from conftest import rig  # noqa: F401 — pytest fixture


def test_overcurrent_protection(rig):
    """Motor must disable and latch fault 0x05 on a phase short-to-ground."""
    hil, dut = rig

    hil.set_motor_current(10.0)
    hil.advance(100)
    assert dut.motor_enabled is True
    assert dut.fault_code == 0x00

    hil.inject_fault("phase_current_short_to_ground")
    hil.advance(50)

    assert dut.motor_enabled is False, "Motor should be disabled after overcurrent fault"
    assert dut.fault_code == 0x05, f"Expected fault code 0x05, got 0x{dut.fault_code:02X}"

    hil.clear_faults()
    hil.advance(150)
    assert dut.motor_enabled is True, "Motor should re-enable after the fault clears"
    assert dut.fault_code == 0x00


def test_normal_operation_no_fault(rig):
    """Motor stays enabled under normal current with no faults."""
    hil, dut = rig

    hil.set_motor_current(8.0)
    hil.advance(200)

    assert dut.motor_enabled is True
    assert dut.fault_code == 0x00


def test_sensor_drift_does_not_trigger_overcurrent(rig):
    """A 5% sensor drift at normal operating current must not false-trip."""
    hil, dut = rig

    hil.set_motor_current(10.0)
    hil.advance(100)
    assert dut.motor_enabled is True

    hil.inject_fault("current_sensor_drift_5pc")
    hil.advance(100)

    assert dut.motor_enabled is True, "5% drift at 10 A must not trip a 50 A threshold"
    assert dut.fault_code == 0x00


def test_short_overcurrent_spike_does_not_trip(rig):
    """A 10 ms overcurrent spike must not trip the 20 ms debounce.

    This is the harness's discrimination case: if someone breaks the
    debounce logic in the firmware model (or skips it on a real bench),
    this test fails exactly here.
    """
    hil, dut = rig

    hil.set_motor_current(10.0)
    hil.advance(100)
    assert dut.motor_enabled is True

    start = len(hil.trace)
    hil.inject_fault("phase_current_short_to_ground")
    hil.advance(10)  # shorter than the 20 ms debounce window
    hil.clear_faults()
    hil.advance(100)

    assert dut.motor_enabled is True, "A spike shorter than the debounce must not trip"
    assert dut.fault_code == 0x00
    # Final state is not enough: the firmware auto-recovers, so a transient
    # trip would be invisible by now. Assert on the recorded trace instead —
    # no millisecond of the scenario may show a latched fault.
    tripped = any(fc != 0x00 for (_, _, _, _, fc) in hil.trace[start:])
    assert not tripped, "A 10 ms spike must never latch a fault — check the debounce"


def test_brownout_causes_undervoltage_shutdown(rig):
    """A supply brownout must latch fault 0x03 and recover after restore."""
    hil, dut = rig

    hil.set_motor_current(10.0)
    hil.advance(100)
    assert dut.motor_enabled is True

    hil.inject_fault("supply_brownout")
    hil.advance(30)

    assert dut.motor_enabled is False, "Motor should be disabled during brownout"
    assert dut.fault_code == 0x03, f"Expected fault code 0x03, got 0x{dut.fault_code:02X}"

    hil.clear_faults()
    hil.advance(100)
    assert dut.motor_enabled is True, "Motor should re-enable after supply recovery"
    assert dut.fault_code == 0x00
