"""DutInterface — read-only view onto the Device Under Test, as if over CAN.

On a real bench this class would wrap python-can frames to the physical
controller. In the fake rig it is bound to the bench's firmware model.
Either way the tests only ever read two signals: motor_enabled and
fault_code.
"""

FAULT_NONE = 0x00


class DutInterface:
    """Talks to the DUT. In fake mode, bound in-process by the rig."""

    def __init__(self, firmware, node_id: int = 0x12):
        self._firmware = firmware
        self.node_id = node_id

    @property
    def motor_enabled(self) -> bool:
        """Motor enable state as broadcast by the firmware."""
        return self._firmware.motor_enabled

    @property
    def fault_code(self) -> int:
        """Latched diagnostic fault code."""
        return self._firmware.fault_code
