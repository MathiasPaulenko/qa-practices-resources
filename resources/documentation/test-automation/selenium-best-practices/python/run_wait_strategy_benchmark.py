"""Regenerate the wait-strategy measurement artifact against the live playground."""
import argparse
import csv
import statistics
import time
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from selenium_playground import build_driver, open_scenario

DYNAMIC_LOADS = "dynamic-loading/basic-loads/?seed=42&latency=300"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "artifacts" / "wait-strategy-runs.csv"


def load_exercise(driver, run):
    open_scenario(driver, f"{DYNAMIC_LOADS}&probe={run}")
    return WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "dyn-load1")))


def parse_nominal_delay(log_text):
    for line in log_text.splitlines():
        if "content visible after " in line:
            return int(line.split("content visible after ", 1)[1].split("ms", 1)[0])
    raise ValueError(f"nominal delay not found in log: {log_text!r}")


def row(strategy, run, elapsed_ms, visible, nominal):
    return {
        "strategy": strategy,
        "run": run,
        "elapsed_ms": elapsed_ms,
        "visible": str(bool(visible)).lower(),
        "nominal_delay_ms": nominal,
        "dead_time_ms": elapsed_ms - nominal,
    }


def measure_fixed_sleep(driver, run):
    button = load_exercise(driver, run)
    start = time.perf_counter()
    button.click()
    time.sleep(3.0)
    visible = driver.find_element(By.ID, "dyn-content1").is_displayed()
    elapsed_ms = round((time.perf_counter() - start) * 1000)
    nominal = parse_nominal_delay(driver.find_element(By.ID, "dyn-log").text)
    return row("fixed_sleep_3000", run, elapsed_ms, visible, nominal)


def measure_explicit_wait(driver, run):
    button = load_exercise(driver, run)
    start = time.perf_counter()
    button.click()
    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "dyn-content1")))
    elapsed_ms = round((time.perf_counter() - start) * 1000)
    nominal = parse_nominal_delay(driver.find_element(By.ID, "dyn-log").text)
    return row("explicit_wait_default", run, elapsed_ms, True, nominal)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=20)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    driver = build_driver()
    rows = []
    try:
        for run in range(1, args.runs + 1):
            rows.append(measure_fixed_sleep(driver, run))
            rows.append(measure_explicit_wait(driver, run))
    finally:
        driver.quit()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    for strategy in ("fixed_sleep_3000", "explicit_wait_default"):
        values = [int(item["elapsed_ms"]) for item in rows if item["strategy"] == strategy]
        print(
            f"{strategy}: n={len(values)} median={round(statistics.median(values))}ms "
            f"min={min(values)}ms max={max(values)}ms"
        )
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
