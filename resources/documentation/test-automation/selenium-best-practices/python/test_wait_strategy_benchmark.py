import csv
import statistics
import time
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from selenium_playground import open_scenario

ARTIFACT = Path(__file__).resolve().parents[1] / "artifacts" / "wait-strategy-runs.csv"
DYNAMIC_LOADS = "dynamic-loading/basic-loads/?seed=42&latency=300"


def benchmark_rows():
    with ARTIFACT.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_versioned_wait_measurement_matches_the_cited_numbers():
    rows = benchmark_rows()
    assert len(rows) == 40
    assert {row["nominal_delay_ms"] for row in rows} == {"700"}

    for strategy, expected_median in (("fixed_sleep_3000", 3025), ("explicit_wait_default", 1033)):
        values = [int(row["elapsed_ms"]) for row in rows if row["strategy"] == strategy]
        assert len(values) == 20
        assert statistics.median(values) == expected_median


def test_short_fixed_sleep_misses_state_that_explicit_wait_waits_for(driver):
    open_scenario(driver, DYNAMIC_LOADS)
    button = WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.ID, "dyn-load1")))
    button.click()

    time.sleep(0.5)
    visible_early = [el for el in driver.find_elements(By.ID, "dyn-content1") if el.is_displayed()]
    assert visible_early == []

    WebDriverWait(driver, 5).until(EC.visibility_of_element_located((By.ID, "dyn-content1")))
    assert "content visible after 700ms" in driver.find_element(By.ID, "dyn-log").text
