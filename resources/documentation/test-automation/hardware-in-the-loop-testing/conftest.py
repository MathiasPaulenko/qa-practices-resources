"""pytest fixtures for HIL testing.

This fixture is the ONLY file that changes when you migrate from the fake
rig to a real bench: HilRig picks up a real simulator URL and the DUT view
switches to CAN frames. The tests themselves do not change.
"""

import pytest

from hil_rig import HilRig


@pytest.fixture
def rig():
    """Yield a (HilRig, DutInterface) pair with automatic cleanup."""
    hil = HilRig(simulator="fake://motor-bench")
    hil.connect()
    dut = hil.dut_interface(node_id=0x12)

    if not hil.health_check():
        pytest.skip("HIL rig health check failed — skipping test")

    yield hil, dut

    hil.reset_faults()
    hil.shutdown()
