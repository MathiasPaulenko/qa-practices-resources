"""Hardware-free BLE test harness using Google's bumble stack.

Two virtual Bluetooth controllers share a LocalLink: one acts as the
peripheral under test (GATT server, advertiser), the other as the central
(test driver). Every scenario measures timing and throughput so the numbers
can be compared across runs in CI.
"""
import argparse
import asyncio
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone

import bumble
from bumble.controller import Controller
from bumble.link import LocalLink
from bumble.device import Device, Peer
from bumble.hci import Address
from bumble.gatt import Service, Characteristic, CharacteristicValue
from bumble.keys import MemoryKeyStore
from bumble.pairing import PairingConfig, PairingDelegate

HARNESS_VERSION = "1.0.0"
SCHEMA_VERSION = 1

CENTRAL_ADDRESS = Address('F0:F0:F0:F0:F0:F0')
PERIPHERAL_ADDRESS = Address('F1:F1:F1:F1:F1:F1')

SPEED_SERVICE_UUID = '50DB505C-8AC4-4738-8448-3B1D9CC09CC5'
SPEED_TX_UUID = 'E789C754-41A1-45F4-A948-A0A1A90DBA53'  # peripheral -> central (notify)
SPEED_RX_UUID = '016A2CC7-E14B-4819-935F-1F56EAE4098D'  # central -> peripheral (write)


class Transcript:
    """Timestamped transcript lines; the test evidence artifact."""

    def __init__(self):
        self.lines = []
        self.t0 = time.monotonic()

    def log(self, scenario: str, message: str):
        elapsed = time.monotonic() - self.t0
        line = f"[{elapsed:7.3f}] [{scenario}] {message}"
        self.lines.append(line)
        print(line)


class VirtualLab:
    """Two emulated BLE devices wired through a shared virtual link."""

    def __init__(self, transcript: Transcript):
        self.transcript = transcript
        self.link = LocalLink()
        ctl_central = Controller('central-controller', link=self.link)
        ctl_peripheral = Controller('peripheral-controller', link=self.link)
        self.central = Device.with_hci(
            'central', CENTRAL_ADDRESS, ctl_central, ctl_central
        )
        self.peripheral = Device.with_hci(
            'peripheral', PERIPHERAL_ADDRESS, ctl_peripheral, ctl_peripheral
        )
        self.central.keystore = MemoryKeyStore()
        self.peripheral.keystore = MemoryKeyStore()
        delegate = PairingDelegate(
            io_capability=PairingDelegate.IoCapability.NO_OUTPUT_NO_INPUT
        )
        pairing_config = PairingConfig(sc=True, mitm=False, bonding=True, delegate=delegate)
        self.central.pairing_config_factory = lambda connection: pairing_config
        self.peripheral.pairing_config_factory = lambda connection: pairing_config

        self.rx_writes = []
        self.speed_tx = Characteristic(
            SPEED_TX_UUID,
            Characteristic.Properties.NOTIFY | Characteristic.Properties.READ,
            Characteristic.READABLE,
            CharacteristicValue(read=lambda connection: bytes([0])),
        )
        speed_rx = Characteristic(
            SPEED_RX_UUID,
            Characteristic.Properties.WRITE | Characteristic.Properties.WRITE_WITHOUT_RESPONSE,
            Characteristic.WRITEABLE,
            CharacteristicValue(write=self._on_write),
        )
        self.peripheral.add_service(Service(SPEED_SERVICE_UUID, [self.speed_tx, speed_rx]))

    def _on_write(self, connection, value):
        self.rx_writes.append(bytes(value))

    async def power_on(self):
        await self.central.power_on()
        await self.peripheral.power_on()
        self.peripheral.gatt_server.max_mtu = 517
        await self.peripheral.start_advertising(auto_restart=True)


async def scenario_discovery(lab: VirtualLab):
    t = lab.transcript
    t0 = time.monotonic()
    found = asyncio.Event()
    rssi = {}

    def on_advertisement(advertisement):
        if str(advertisement.address) == str(PERIPHERAL_ADDRESS):
            rssi['value'] = advertisement.rssi
            found.set()

    lab.central.on('advertisement', on_advertisement)
    await lab.central.start_scanning()
    await asyncio.wait_for(found.wait(), timeout=5.0)
    elapsed_ms = (time.monotonic() - t0) * 1000
    await lab.central.stop_scanning()
    t.log('discovery', f'advertisement received {elapsed_ms:.1f} ms after scan start, rssi={rssi.get("value")}')
    return {'time_to_first_advertisement_ms': round(elapsed_ms, 2), 'rssi': rssi.get('value')}


async def connect(lab: VirtualLab):
    t0 = time.monotonic()
    connection = await lab.central.connect(str(PERIPHERAL_ADDRESS))
    elapsed_ms = (time.monotonic() - t0) * 1000
    return connection, elapsed_ms


async def scenario_connection(lab: VirtualLab):
    connection, elapsed_ms = await connect(lab)
    lab.transcript.log('connection', f'link established in {elapsed_ms:.1f} ms')
    return connection, {'connection_time_ms': round(elapsed_ms, 2)}


async def scenario_mtu_throughput(lab: VirtualLab, mtu: int, duration_s: float = 2.0):
    """Measure notification throughput at a given ATT MTU.

    The MTU exchange happens once per connection (spec Vol 3, Part F 3.4.2.1),
    so each measurement uses a fresh connection. Payload is sized to the
    negotiated MTU minus the 3-byte ATT notification header.
    """
    t = lab.transcript
    connection, _ = await connect(lab)
    async with Peer(connection) as peer:
        new_mtu = await peer.request_mtu(mtu)
        chars = await peer.discover_characteristics()
        tx = next(c for c in chars if str(c.uuid).lower() == SPEED_TX_UUID.lower())

        received = {'bytes': 0, 'packets': 0}

        def on_notification(value):
            received['bytes'] += len(value)
            received['packets'] += 1

        await peer.subscribe(tx, on_notification)

        payload = bytes(new_mtu - 3)
        flood_stop = asyncio.Event()

        async def flood():
            while not flood_stop.is_set():
                await lab.peripheral.notify_subscribers(lab.speed_tx, payload)
                await asyncio.sleep(0)

        flood_task = asyncio.create_task(flood())
        t0 = time.monotonic()
        await asyncio.sleep(duration_s)
        flood_stop.set()
        await flood_task
        elapsed = time.monotonic() - t0

        await peer.unsubscribe(tx)
    await connection.disconnect()
    await asyncio.sleep(0.1)

    kbps = received['bytes'] * 8 / elapsed / 1000
    t.log(
        'throughput',
        f'mtu={new_mtu} payload={len(payload)}B: {received["packets"]} notifications, '
        f'{received["bytes"]} bytes in {elapsed:.2f}s -> {kbps:.0f} kbps effective',
    )
    return {
        'requested_mtu': mtu,
        'negotiated_mtu': new_mtu,
        'payload_bytes': len(payload),
        'notifications': received['packets'],
        'bytes_received': received['bytes'],
        'duration_s': round(elapsed, 3),
        'effective_throughput_kbps': round(kbps, 1),
    }


async def scenario_latency(lab: VirtualLab, connection, samples: int = 50):
    t = lab.transcript
    async with Peer(connection) as peer:
        chars = await peer.discover_characteristics()
        rx = next(c for c in chars if str(c.uuid).lower() == SPEED_RX_UUID.lower())
        tx = next(c for c in chars if str(c.uuid).lower() == SPEED_TX_UUID.lower())

        read_times = []
        for _ in range(samples):
            t0 = time.monotonic()
            await peer.read_value(tx)
            read_times.append((time.monotonic() - t0) * 1000)

        write_times = []
        for i in range(samples):
            t0 = time.monotonic()
            await peer.write_value(rx, bytes([i % 256]), with_response=True)
            write_times.append((time.monotonic() - t0) * 1000)

    result = {
        'samples': samples,
        'read_rtt_ms': {
            'mean': round(statistics.mean(read_times), 2),
            'p95': round(sorted(read_times)[int(len(read_times) * 0.95) - 1], 2),
        },
        'write_with_response_rtt_ms': {
            'mean': round(statistics.mean(write_times), 2),
            'p95': round(sorted(write_times)[int(len(write_times) * 0.95) - 1], 2),
        },
    }
    t.log(
        'latency',
        f'read rtt mean={result["read_rtt_ms"]["mean"]} ms, '
        f'write-with-response rtt mean={result["write_with_response_rtt_ms"]["mean"]} ms '
        f'({samples} samples each)',
    )
    return result


async def scenario_pairing(lab: VirtualLab, connection):
    t = lab.transcript
    t0 = time.monotonic()
    await connection.pair()
    elapsed_ms = (time.monotonic() - t0) * 1000
    encrypted = connection.encryption != 0
    keys = await lab.central.keystore.get_all()
    t.log(
        'pairing',
        f'LE Secure Connections pairing in {elapsed_ms:.1f} ms, encryption active={encrypted}, '
        f'bonding keys stored={len(keys) if keys else 0}',
    )
    return {
        'pairing_time_ms': round(elapsed_ms, 2),
        'encryption_active': bool(encrypted),
        'bonding_keys_stored': len(keys) if keys else 0,
    }


async def scenario_reconnection(lab: VirtualLab, connection, cycles: int = 3):
    t = lab.transcript
    times = []
    failures = 0
    for i in range(cycles):
        await connection.disconnect()
        await asyncio.sleep(0.1)
        try:
            connection, elapsed_ms = await connect(lab)
            times.append(elapsed_ms)
            t.log('reconnection', f'cycle {i + 1}/{cycles}: reconnected in {elapsed_ms:.1f} ms')
        except Exception as exc:  # evidence over elegance
            failures += 1
            t.log('reconnection', f'cycle {i + 1}/{cycles}: FAILED ({exc})')
    return {
        'cycles': cycles,
        'failures': failures,
        'reconnect_time_ms_mean': round(statistics.mean(times), 2) if times else None,
    }, connection


async def run_harness(duration_s: float = 2.0):
    transcript = Transcript()
    lab = VirtualLab(transcript)
    await lab.power_on()
    transcript.log('setup', 'virtual controllers powered on, peripheral advertising')

    results = {
        'schema_version': SCHEMA_VERSION,
        'harness_version': HARNESS_VERSION,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'environment': {
            'bumble_version': getattr(bumble, '__version__', 'unknown'),
            'python_version': platform.python_version(),
            'platform': platform.system(),
        },
        'note': (
            'Virtual link: no RF impairments. Numbers measure protocol-stack cost and are '
            'reproducible CI baselines, not radio performance. Validate on hardware for RF budgets.'
        ),
        'scenarios': {},
    }

    results['scenarios']['discovery'] = await scenario_discovery(lab)
    connection, conn_result = await scenario_connection(lab)
    results['scenarios']['connection'] = conn_result
    await connection.disconnect()
    await asyncio.sleep(0.1)

    throughput = []
    for mtu in (23, 185, 517):
        throughput.append(await scenario_mtu_throughput(lab, mtu, duration_s))
    results['scenarios']['throughput_by_mtu'] = throughput
    connection, _ = await connect(lab)

    results['scenarios']['att_latency'] = await scenario_latency(lab, connection)
    results['scenarios']['pairing'] = await scenario_pairing(lab, connection)
    reconn, connection = await scenario_reconnection(lab, connection)
    results['scenarios']['reconnection'] = reconn

    await connection.disconnect()
    await lab.peripheral.stop_advertising()
    await asyncio.sleep(0.2)
    await lab.central.power_off()
    await lab.peripheral.power_off()
    transcript.log('teardown', 'disconnected cleanly, controllers powered off')
    results['transcript'] = transcript.lines
    return results


def main():
    parser = argparse.ArgumentParser(description='Hardware-free BLE test harness (bumble)')
    parser.add_argument('--duration', type=float, default=2.0, help='seconds per throughput measurement')
    parser.add_argument('--json-out', default='throughput-results.json', help='path for the JSON results artifact')
    args = parser.parse_args()

    results = asyncio.run(run_harness(args.duration))
    with open(args.json_out, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print(f'\nresults written to {args.json_out}')


if __name__ == '__main__':
    sys.exit(main())
