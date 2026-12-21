import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "regression-test-cases-source.json").read_text(encoding="utf-8"))
FIELDS = [
    "id",
    "tier",
    "priority",
    "scenario",
    "preconditions",
    "testData",
    "steps",
    "expectedOracle",
    "automation",
    "playgroundUrl",
]


def main() -> None:
    json_path = ROOT / "regression-test-cases.json"
    csv_path = ROOT / "regression-test-cases.csv"
    json_path.write_text(json.dumps(CASES, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(CASES)


if __name__ == "__main__":
    main()
