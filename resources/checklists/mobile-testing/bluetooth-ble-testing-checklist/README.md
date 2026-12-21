# Bluetooth & BLE Testing Checklist — Companion

Companion resource for [Bluetooth & BLE Testing Checklist](https://qapractices.com/checklists/bluetooth-ble-testing-checklist/).

## Contents

- `ble_harness.py` — hardware-free BLE test harness built on [bumble](https://github.com/google/bumble), Google's Bluetooth stack in Python. Two virtual controllers share a `LocalLink`: one plays the peripheral under test (advertiser + GATT server), the other the central (test driver). The harness walks the checklist's core scenarios end to end — discovery, connection, ATT MTU negotiation, notification throughput, read/write latency, LE Secure Connections pairing with bonding, and disconnect/reconnect cycles — and writes a versioned JSON artifact with every measurement.
- `tests/test_ble_harness.py` — executable subset of the checklist: advertiser discoverability, connection establishment, GATT service and characteristic discovery, MTU negotiation off the 23-byte default, throughput scaling with MTU, pairing encryption and bonding-key storage, bonded reconnection, write round trip.
- `throughput-results.json` — captured baseline artifact (schema v1) from a reference run, so CI runs can diff numbers against a committed baseline instead of hardcoding absolute values.
- `generate-evidence-charts.py` — regenerates the throughput-vs-MTU evidence charts (`ble-throughput-mtu-scaling.svg` desktop, `-mobile.svg` small screens) from the artifact deterministically: same artifact, byte-identical SVGs. These are the charts embedded in the article.

## Requirements

- Python 3.10+, `pip install -r requirements.txt`

## Usage

Run the measurement harness and produce the JSON artifact:

```bash
python ble_harness.py --duration 2 --json-out throughput-results.json
```

Run the executable checklist subset:

```bash
pytest tests/ -q
```

Expected output: `8 passed`.

Regenerate the evidence charts after refreshing the baseline artifact:

```bash
python generate-evidence-charts.py
```

## What the numbers mean (and what they don't)

The virtual link has no RF impairments: no interference, no attenuation, no retransmissions. What you measure here is protocol-stack cost — ATT header amortization, MTU negotiation effects, pairing and connection procedure timing — which is exactly what makes the harness useful as a CI regression gate. In the reference run, notification throughput scales from ~2.3 Mbps at the default 23-byte MTU to ~8.7 Mbps at MTU 517 purely because the 3-byte ATT header is amortized over a larger payload. On real radios the absolute numbers are lower and the variance is higher, but the scaling relationship is the one you validate with this harness first.

One more emulation limit: the virtual devices never reboot within a run, so the bonded-reconnection test exercises the key-reuse path but cannot distinguish bonded keys from session keys — keys live in memory either way. What the pairing test does verify is that bonding was *negotiated* (both sides requested it in the SMP exchange), which is the assertion a real peripheral fails when its security configuration is wrong. Whether keys survive a power cycle is a hardware test per the checklist.

Radio-frequency budgets — range, interference resilience, power consumption, coexistence with Wi-Fi — need physical hardware per the checklist; no emulator can stand in for a spectrum analyzer or a power profiler.

## Related

- Article EN: https://qapractices.com/checklists/bluetooth-ble-testing-checklist/
- Article ES: https://qapractices.com/es/checklists/bluetooth-ble-testing-checklist/
