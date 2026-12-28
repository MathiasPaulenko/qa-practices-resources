"""Probe the locator-rot playground scenario and write the evidence JSON.

The JSON is the machine-readable proof behind the article's claims: at seed
42 the button id mutates on every click, the visible label mutates on every
click, the list reshuffles on every interaction, and only the data-testid
contract survives all of it. Re-run to verify the scenario still behaves
the way the article describes:

    python tests/probe_locator_rot.py

Output: evidence/locator-rot-mutation-seed-42-2026-12-25.json
The file is stable between runs as long as the scenario logic is unchanged —
no timestamps, no machine-dependent values.
"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://qapractices.com/playground/flaky-elements/locator-rot/?seed=42"
import sys as _sys

from evidence_output import compare_json_leaves, resolve_evidence_dir  # noqa: E402

OUT = resolve_evidence_dir("--write-canonical" in _sys.argv) / "locator-rot-mutation-seed-42-2026-12-25.json"
SETTLE_MS = 400


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1120, "height": 630})
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(1000)

        result = {
            "scenario": "/playground/flaky-elements/locator-rot/",
            "seed": 42,
            "methodology": (
                "Python Playwright probe against production, captured "
                "2026-12-25. Each mutation step waits 400 ms for the Angular "
                "render to flush before reading the DOM."
            ),
        }

        # The morphing id: changes on every click, and the original id
        # locator is dead after the first mutation.
        ids = [page.get_by_test_id("flaky-morph").get_attribute("id")]
        for _ in range(3):
            page.get_by_test_id("flaky-morph").click()
            page.wait_for_timeout(SETTLE_MS)
            ids.append(page.get_by_test_id("flaky-morph").get_attribute("id"))
        result["morphIdSequence"] = ids
        result["morphIdChangesPerClick"] = [
            ids[i + 1] != ids[i] for i in range(len(ids) - 1)
        ]
        result["originalIdLocatorAliveAfterMutations"] = (
            page.locator(f"#{ids[0]}").count() > 0
        )
        result["testidResolvesThroughout"] = (
            page.get_by_test_id("flaky-morph").count() == 1
        )
        result["morphExerciseCompleted"] = page.locator(
            "#flaky-morph-done"
        ).is_visible()

        # The chameleon label: mutates on every click, so a locator written
        # against the initial label dies even though the button never moved.
        texts = [page.get_by_test_id("flaky-chameleon").inner_text().strip()]
        for _ in range(3):
            page.get_by_test_id("flaky-chameleon").click()
            page.wait_for_timeout(SETTLE_MS)
            texts.append(
                page.get_by_test_id("flaky-chameleon").inner_text().strip()
            )
        result["chameleonTextSequence"] = texts
        result["chameleonTextChangesPerClick"] = [
            texts[i + 1] != texts[i] for i in range(len(texts) - 1)
        ]
        result["initialTextLocatorAliveAtEnd"] = (
            page.get_by_role("button", name=texts[0], exact=True).count() > 0
        )
        result["chameleonExerciseCompleted"] = page.locator(
            "#flaky-chameleon-done"
        ).is_visible()

        # The shuffling list: order changes after every interaction. At seed
        # 42 the zebra happens to stay in position 0 after the first shuffle —
        # a positional locator passes by luck, which is exactly why position
        # is not an identity.
        order_before = [
            text.strip()
            for text in page.locator(
                "#flaky-order-list li button"
            ).all_inner_texts()
        ]
        positional_target = order_before[0]
        page.locator("#flaky-order-list li button").first.click()
        page.wait_for_timeout(SETTLE_MS)
        order_after = [
            text.strip()
            for text in page.locator(
                "#flaky-order-list li button"
            ).all_inner_texts()
        ]
        result["orderBeforeFirstClick"] = order_before
        result["orderAfterFirstClick"] = order_after
        result["orderChangedAfterClick"] = order_after != order_before
        result["positionalClickHitItem"] = positional_target
        result["positionalClickWasZebraByLuck"] = positional_target == "zebra"

        page.get_by_test_id("order-item-zebra").click()
        page.wait_for_timeout(SETTLE_MS)
        result["orderExerciseCompletedByIdentity"] = page.locator(
            "#flaky-order-done"
        ).is_visible()

        browser.close()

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
