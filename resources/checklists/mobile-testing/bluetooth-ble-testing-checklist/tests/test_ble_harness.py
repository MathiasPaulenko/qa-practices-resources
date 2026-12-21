"""pytest suite mapping the sections of the BLE testing checklist.

Each test exercises one checklist area against the virtual lab: discovery,
connection, GATT, throughput, pairing/bonding and reconnection. The virtual
link has no RF impairments, so budgets here are emulation baselines — tighten
or loosen them when the same tests run against real hardware.
"""
import asyncio

from ble_harness import (
    SPEED_SERVICE_UUID,
    SPEED_TX_UUID,
    VirtualLab,
    Transcript,
    connect,
    scenario_mtu_throughput,
)
from bumble.device import Peer


def run(coro):
    return asyncio.run(coro, debug=False)


def make_lab():
    """Build a fresh virtual lab. Must be called inside a running event loop:
    the bumble Controller constructor binds futures to the current loop."""
    return VirtualLab(Transcript())


def test_advertiser_is_discoverable():
    """Discovery section: the peripheral must be found within the scan budget."""
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        found = asyncio.Event()

        def on_advertisement(advertisement):
            found.set()

        lab.central.on('advertisement', on_advertisement)
        await lab.central.start_scanning()
        await asyncio.wait_for(found.wait(), timeout=5.0)
        await lab.central.stop_scanning()

    run(scenario())


def test_connection_establishment():
    """Connection section: connect succeeds and reports connection parameters."""
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        connection, elapsed_ms = await connect(lab)
        assert elapsed_ms < 5000, f'connection took {elapsed_ms:.0f} ms'
        assert connection.parameters is not None
        await connection.disconnect()

    run(scenario())


def test_gatt_service_discovery():
    """GATT section: the speed service and both characteristics are discoverable."""
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        connection, _ = await connect(lab)
        async with Peer(connection) as peer:
            services = await peer.discover_services()
            uuids = [str(s.uuid).lower() for s in services]
            assert SPEED_SERVICE_UUID.lower() in uuids
            chars = await peer.discover_characteristics()
            char_uuids = [str(c.uuid).lower() for c in chars]
            assert SPEED_TX_UUID.lower() in char_uuids
        await connection.disconnect()

    run(scenario())


def test_mtu_negotiation():
    """GATT section: requesting MTU 185 must negotiate away from the 23-byte default."""
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        connection, _ = await connect(lab)
        async with Peer(connection) as peer:
            negotiated = await peer.request_mtu(185)
            assert negotiated >= 185, f'MTU stayed at {negotiated}'
        await connection.disconnect()

    run(scenario())


def test_throughput_scales_with_mtu():
    """Throughput section: larger ATT MTU must yield measurably higher throughput.

    This is the single most important measurement in BLE performance work:
    the ATT header cost is amortized over the payload, so effective throughput
    scales with (mtu - 3) / mtu until link-layer limits dominate.
    """
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        small = await scenario_mtu_throughput(lab, mtu=23, duration_s=1.0)
        large = await scenario_mtu_throughput(lab, mtu=517, duration_s=1.0)
        assert small['negotiated_mtu'] == 23
        assert large['negotiated_mtu'] >= 500
        assert large['bytes_received'] > small['bytes_received'], (
            f"mtu 517 yielded {large['bytes_received']} B vs "
            f"{small['bytes_received']} B at mtu 23"
        )

    run(scenario())


def test_pairing_encrypts_and_bonds():
    """Pairing section: LE Secure Connections pairing encrypts the link and stores keys."""
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        connection, _ = await connect(lab)
        await connection.pair()
        assert connection.encryption != 0, 'link is not encrypted after pairing'
        keys = await lab.central.keystore.get_all()
        assert keys, 'no bonding keys stored'
        # Bonding is negotiated: both sides must request it, or the keys are
        # session-only. This is the assertion a real peripheral fails when its
        # SMP configuration does not support bonding.
        session = lab.central.smp_manager.sessions[connection.handle]
        assert session.bonding, 'peer did not negotiate bonding — keys are session-only'
        await connection.disconnect()

    run(scenario())


def test_bonded_reconnection():
    """Connection stability section: a bonded peripheral reconnects cleanly."""
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        connection, _ = await connect(lab)
        await connection.pair()
        await connection.disconnect()
        await asyncio.sleep(0.1)
        connection, elapsed_ms = await connect(lab)
        assert connection is not None
        # Bonded devices re-encrypt from stored keys without a new pairing
        # exchange. Note: within one process the virtual devices never reboot,
        # so this exercises the key-reuse path but cannot distinguish bonded
        # keys from session keys — that distinction needs power-cycle tests on
        # real hardware.
        await connection.encrypt()
        assert connection.encryption != 0, 'link did not re-encrypt after reconnect'
        await connection.disconnect()

    run(scenario())


def test_write_round_trip():
    """GATT section: writes with response reach the peripheral application."""
    async def scenario():
        lab = make_lab()
        await lab.power_on()
        connection, _ = await connect(lab)
        async with Peer(connection) as peer:
            chars = await peer.discover_characteristics()
            rx = next(
                c for c in chars
                if str(c.uuid).lower() == '016a2cc7-e14b-4819-935f-1f56eae4098d'
            )
            await peer.write_value(rx, b'\xde\xad\xbe\xef', with_response=True)
            await asyncio.sleep(0.05)
            assert b'\xde\xad\xbe\xef' in lab.rx_writes
        await connection.disconnect()

    run(scenario())
