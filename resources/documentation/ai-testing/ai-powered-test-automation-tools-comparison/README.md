# Testim Alternatives Comparison — Companion

Companion for [Testim Alternatives: Pricing, Lock-in, Self-Healing Proof](https://qapractices.com/documentation/ai-powered-test-automation-tools-comparison). The article's claims about locator rot, fallback chains and false greens are executable here against the seed-deterministic QAPractices playground.

## Files

| File | Contents |
|---|---|
| `src/self_healing_fallback.py` | Identity-checked fallback chain for Selenium 4.x: every candidate must confirm an identity anchor before it counts as a heal, with a full decision log |
| `src/smart_tests_subset.sh` | CloudBees Smart Tests (formerly Launchable) predictive selection with the current `smart-tests` CLI sequence |
| `tests/test_self_healing_fallback.py` | Five browser tests against the live locator-rot playground, including the wrong-element rejection case |
| `tests/probe_locator_rot.py` | Regenerates the locator-rot evidence JSON (id/label/order mutation sequence at seed 42) |
| `tests/probe_locator_playground.py` | Regenerates the wide-vs-anchored evidence JSON (2,000 vs 1 match counts) |
| `evidence/locator-rot-mutation-seed-42-2026-12-25.json` | Captured mutation sequence: ids, labels, order shuffles and locator survival |
| `evidence/locator-playground-wide-vs-anchored-seed-42-2026-12-25.json` | Captured match counts: broad fallback matches 2,000 nodes, anchored target 1, overlap 1 |
| `tool-facts.json` | Verified pricing/licensing/mechanism matrix for the ten tools in the comparison, with sources and verification date |
| Root `.github/workflows/ai-test-automation-comparison.yml` | CI workflow running the browser suite on every change to this companion |

## Running the browser suite

```bash
python -m pip install selenium pytest
python -m pytest tests/test_self_healing_fallback.py -v
```

The suite runs headless Chrome against `https://qapractices.com/playground/flaky-elements/locator-rot/?seed=42`. The 2026-12-25 verification run passed 5/5 with Python 3.15 and selenium 4.53.

Discriminable cases the suite protects:

- `test_fallback_heals_after_id_mutation` depends on `data-testid` surviving the id mutation. If the playground drops the attribute, this test fails.
- `test_wrong_element_heal_is_rejected` depends on the identity anchor being enforced. Remove the identity check from the helper and the wrong-element heal passes — this test fails.
- `test_fallback_without_identity_anchor_accepts_wrong_element` is the control: the same chain *without* the anchor heals to the wrong button. That is the false-green mechanism, demonstrated in one assertion.

## Regenerating the evidence

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/probe_locator_rot.py
python tests/probe_locator_playground.py
```

Both probes hit production and rewrite the JSONs under `evidence/`. The files carry no timestamps or machine-dependent values, so a clean run against an unchanged scenario produces byte-identical output. If a probe result ever diverges from the versioned JSON, either the playground scenario changed or the article is stale — both are worth knowing.

## Requirements

- Python 3.13+
- selenium 4.x and a local Chrome for the fallback tests
- Python Playwright for the probes
- `smart-tests` CLI (optional, only for the predictive-selection script): `pip install smart-tests`

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence (byte equality where the artifact is deterministic, key fields where it is measurement data). Rewriting the canonical evidence is a maintenance operation and requires the explicit `--write-canonical` flag.
