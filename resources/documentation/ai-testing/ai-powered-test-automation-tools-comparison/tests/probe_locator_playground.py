"""Probe the large-DOM locator playground and write the evidence JSON.

The JSON is the machine-readable proof behind the article's false-pass
claim: the broad fallback locator ``.ld-wide-node`` matches 2,000 elements
at seed 42, the intended target ``#ld-lab-wide-target`` matches exactly one,
and that target sits inside the broad set — so a healed lookup can return
an element while being wrong about which one. Re-run to verify:

    python tests/probe_locator_playground.py

Output: evidence/locator-playground-wide-vs-anchored-seed-42-2026-12-25.json
The file is stable between runs — match counts are seed-deterministic and
evaluation timings are intentionally excluded because they are machine noise.
"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://qapractices.com/playground/large-dom/locator-playground/?seed=42"
import sys as _sys

from evidence_output import compare_json_leaves, resolve_evidence_dir  # noqa: E402

OUT = resolve_evidence_dir("--write-canonical" in _sys.argv) / "locator-playground-wide-vs-anchored-seed-42-2026-12-25.json"


def evaluate(page, locator: str, kind: str = "css") -> dict:
    page.select_option("#ld-locator-kind", kind)
    page.fill("#ld-locator-input", locator)
    page.click("#ld-locator-run")
    page.wait_for_timeout(1500)
    return page.locator("#ld-locator-results").evaluate(
        """el => ({
            matchCount: el.getAttribute('data-match-count'),
            strictModeRisk: el.getAttribute('data-strict-mode-risk'),
            runState: el.getAttribute('data-run-state'),
            locator: el.getAttribute('data-locator')
        })"""
    )


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(URL, wait_until="networkidle")
        try:
            page.wait_for_selector(
                '#ld-locator-lab[data-render-state="ready"]', timeout=20000
            )
        except Exception:
            pass

        broad = evaluate(page, ".ld-wide-node")
        anchored = evaluate(page, "#ld-lab-wide-target")

        # Comparison mode: is the anchored target inside the broad set?
        page.check("#ld-locator-compare-toggle")
        page.wait_for_timeout(300)
        page.select_option("#ld-locator-kind", "css")
        page.fill("#ld-locator-input", ".ld-wide-node")
        page.select_option("#ld-locator-kind-b", "css")
        page.fill("#ld-locator-input-b", "#ld-lab-wide-target")
        page.click("#ld-locator-run")
        page.wait_for_timeout(2000)
        comparison = page.locator("#ld-locator-results").evaluate(
            """el => ({
                broadMatchCount: el.getAttribute('data-match-count'),
                anchoredMatchCount: el.getAttribute('data-b-match-count'),
                overlapCount: el.getAttribute('data-overlap-count'),
                nodeSet: el.getAttribute('data-node-set')
            })"""
        )

        # Ground truth counted straight from the DOM, independent of the widget.
        truth = page.evaluate(
            """() => ({
                wideNodes: document.querySelectorAll('.ld-wide-node').length,
                targetNodes: document.querySelectorAll('#ld-lab-wide-target').length
            })"""
        )
        browser.close()

    result = {
        "scenario": "/playground/large-dom/locator-playground/",
        "seed": 42,
        "methodology": (
            "Python Playwright probe against production, captured 2026-12-25. "
            "Match counts read from the lab's own data attributes and "
            "cross-checked against a direct DOM count."
        ),
        "broadCss": broad,
        "anchoredCss": anchored,
        "comparison": comparison,
        "domGroundTruth": truth,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
    if "--write-canonical" not in _sys.argv:
        from evidence_output import CANONICAL

        print()
        print(f"reproduction written under {OUT.parent.relative_to(Path(__file__).resolve().parent.parent)} — canonical evidence untouched")
        print("comparison vs canonical evidence:")
        canonical_file = CANONICAL / OUT.name
        if canonical_file.exists():
            compare_json_leaves(OUT, canonical_file, OUT.name)
        else:
            print(f"  {OUT.name}: no canonical counterpart")
    else:
        print("canonical evidence overwritten (--write-canonical); no comparison to report")


if __name__ == "__main__":
    main()
