#!/usr/bin/env python3
"""Verify that the excerpt dataset still matches the rendered public pages.

This is an optional live check, not part of the offline unit tests. Vendor pages
can change; a mismatch means the excerpt or capture must be refreshed, not that
the scan itself is invalid.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "vendor-evidence-excerpts.csv"


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def main() -> int:
    rows = list(csv.DictReader(DATASET.open(encoding="utf-8")))
    urls = list(dict.fromkeys(row["source_url"] for row in rows))
    rendered: dict[str, str] = {}
    failures: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        try:
            for url in urls:
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=45000)
                    page.wait_for_timeout(2200)
                    rendered[url] = normalize(page.locator("body").inner_text())
                except Exception as exc:
                    failures.append(f"ERROR {url}: {exc}")
        finally:
            browser.close()

    for row in rows:
        label = f"{row['vendor']} / {row['category']}"
        page_text = rendered.get(row["source_url"])
        excerpt = normalize(row["exact_excerpt"])
        if page_text is None:
            failures.append(f"ERROR {label}: source page unavailable")
        elif excerpt in page_text:
            print(f"OK {label}")
        else:
            failures.append(f"MISS {label}: {excerpt[:100]}")

    for failure in failures:
        print(failure)
    print(f"checked {len(rows)} excerpts across {len(urls)} public pages")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
