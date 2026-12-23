#!/usr/bin/env python3
"""Estimate monthly mobile-test infrastructure cost from dated public pricing.

The inputs are device-minutes, not wall-clock suite minutes. Running the same
five-minute suite against ten devices consumes fifty device-minutes.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PRICING = ROOT / "data" / "device-cloud-pricing.json"


@dataclass(frozen=True)
class Usage:
    android_minutes: float
    ios_minutes: float
    parallel: int
    days_per_month: int
    android_virtual_fraction: float

    @property
    def total_minutes(self) -> float:
        return self.android_minutes + self.ios_minutes


def load_pricing(path: Path = DEFAULT_PRICING) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def validate_usage(usage: Usage) -> None:
    if usage.android_minutes < 0 or usage.ios_minutes < 0:
        raise ValueError("device minutes cannot be negative")
    if usage.parallel < 1:
        raise ValueError("parallel must be at least 1")
    if usage.days_per_month < 1 or usage.days_per_month > 31:
        raise ValueError("days-per-month must be between 1 and 31")
    if not 0 <= usage.android_virtual_fraction <= 1:
        raise ValueError("android-virtual-fraction must be between 0 and 1")


def money(value: float) -> float:
    return round(value + 1e-9, 2)


def estimate(usage: Usage, pricing: dict[str, Any] | None = None) -> dict[str, Any]:
    validate_usage(usage)
    pricing = pricing or load_pricing()

    github = pricing["githubActions"]["ratesPerMinute"]
    github_cost = (
        usage.android_minutes * github["linux2CoreX64"]
        + usage.ios_minutes * github["macos3Or4Core"]
    )

    firebase = pricing["firebaseTestLab"]
    android_virtual = usage.android_minutes * usage.android_virtual_fraction
    android_physical = usage.android_minutes - android_virtual
    physical_minutes = android_physical + usage.ios_minutes
    virtual_free = firebase["freeMinutesPerDay"]["androidVirtual"] * usage.days_per_month
    physical_free = firebase["freeMinutesPerDay"]["physical"] * usage.days_per_month
    firebase_virtual_cost = max(0.0, android_virtual - virtual_free) * (
        firebase["ratesPerDeviceHour"]["androidVirtual"] / 60
    )
    firebase_physical_cost = max(0.0, physical_minutes - physical_free) * (
        firebase["ratesPerDeviceHour"]["physical"] / 60
    )
    firebase_cost = firebase_virtual_cost + firebase_physical_cost

    aws = pricing["awsDeviceFarm"]
    aws_metered_cost = usage.total_minutes * aws["meteredRatePerDeviceMinute"]
    platform_count = int(usage.android_minutes > 0) + int(usage.ios_minutes > 0)
    aws_unmetered_cost = aws["unmeteredSlotPerMonth"] * usage.parallel * platform_count

    browserstack = pricing["browserStackAppAutomate"]
    browserstack_cost = (
        browserstack["deviceCloudPerParallelPerMonthAnnualBilling"] * usage.parallel
        if usage.total_minutes > 0
        else 0.0
    )

    rows = [
        {
            "option": "GitHub-hosted emulator/simulator runners",
            "monthlyCostUsd": money(github_cost),
            "billingUnit": "runner minute",
            "caveat": "Android on Linux x64 and iOS on standard macOS; excludes queueing and maintenance.",
        },
        {
            "option": "Firebase Test Lab Blaze",
            "monthlyCostUsd": money(firebase_cost),
            "billingUnit": "device minute after daily allowances",
            "caveat": "Deprecated; published shutdown date is 2027-09-30. Android virtual fraction is configurable.",
        },
        {
            "option": "AWS Device Farm metered",
            "monthlyCostUsd": money(aws_metered_cost),
            "billingUnit": "device minute",
            "caveat": "Includes install, execution and uninstall time; ignores the one-time 1,000-minute trial.",
        },
        {
            "option": "AWS Device Farm unmetered",
            "monthlyCostUsd": money(aws_unmetered_cost),
            "billingUnit": "device slot per OS family per month",
            "caveat": "Uses the requested parallel count for each active OS family; real slot sharing may lower this estimate.",
        },
        {
            "option": "BrowserStack App Automate Device Cloud",
            "monthlyCostUsd": money(browserstack_cost),
            "billingUnit": "parallel test per month, annual billing",
            "caveat": "Public entry plan; unlimited minutes but concurrency is capped by purchased parallels.",
        },
    ]
    rows.sort(key=lambda row: row["monthlyCostUsd"])

    return {
        "schemaVersion": 1,
        "input": {
            "androidMinutesPerMonth": usage.android_minutes,
            "iosMinutesPerMonth": usage.ios_minutes,
            "parallel": usage.parallel,
            "daysPerMonth": usage.days_per_month,
            "androidVirtualFraction": usage.android_virtual_fraction,
        },
        "assumptions": pricing["notes"]
        + [
            "Inputs are device-minutes; multiply suite wall minutes by the number of devices in the matrix.",
            "The Firebase estimate approximates per-test minute rounding from monthly aggregates.",
            "Local hardware purchase, engineer maintenance time, queueing delay and failure retry cost are not included.",
        ],
        "cheapest": rows[0]["option"],
        "results": rows,
    }


def write_csv(results: list[dict[str, Any]], fh: Any) -> None:
    writer = csv.DictWriter(fh, fieldnames=["option", "monthlyCostUsd", "billingUnit", "caveat"])
    writer.writeheader()
    writer.writerows(results)


def print_text(report: dict[str, Any]) -> None:
    print("Monthly mobile-test infrastructure estimate")
    print(
        "Input: "
        f"Android {report['input']['androidMinutesPerMonth']:g} device-min, "
        f"iOS {report['input']['iosMinutesPerMonth']:g} device-min, "
        f"parallel {report['input']['parallel']}"
    )
    for row in report["results"]:
        print(f"${row['monthlyCostUsd']:>9,.2f}  {row['option']}  ({row['billingUnit']})")
    print(f"Cheapest modeled option: {report['cheapest']}")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--android-minutes", type=float, required=True)
    parser.add_argument("--ios-minutes", type=float, required=True)
    parser.add_argument("--parallel", type=int, default=1)
    parser.add_argument("--days-per-month", type=int, default=30)
    parser.add_argument(
        "--android-virtual-fraction",
        type=float,
        default=1.0,
        help="Share of Android minutes that can use Firebase virtual devices (0-1, default 1).",
    )
    parser.add_argument("--pricing", type=Path, default=DEFAULT_PRICING)
    parser.add_argument("--format", choices=["text", "json", "csv"], default="text")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    usage = Usage(
        android_minutes=args.android_minutes,
        ios_minutes=args.ios_minutes,
        parallel=args.parallel,
        days_per_month=args.days_per_month,
        android_virtual_fraction=args.android_virtual_fraction,
    )
    try:
        report = estimate(usage, load_pricing(args.pricing))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True))
    elif args.format == "csv":
        write_csv(report["results"], sys.stdout)
    else:
        print_text(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
