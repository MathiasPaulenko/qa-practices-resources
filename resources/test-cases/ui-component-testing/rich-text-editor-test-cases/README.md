# Rich Text Editor Test Cases — runnable companion

Companion for [Rich Text Editor Test Cases With Live Practice](https://qapractices.com/test-cases/rich-text-editor-test-cases/). The spec runs against the live, seeded QAPractices editor labs; it does not need a local app, credentials or a fake editor fixture.

## Contents

| File | Contents |
|---|---|
| `rich-text-editor-test-cases.csv` | Importable matrix for all 46 TC-RTE cases: preconditions, data, steps, oracle, practice URL, execution environment and priority |
| `rich-text-editor-test-cases.json` | Machine-readable version of the same 46-case matrix |
| `rich-text-editor.spec.ts` | Four Playwright 1.48 checks against production: selection/formatting state, paste sanitization, undo/redo and clipboard contracts |
| `playwright.config.ts` | `baseURL=https://qapractices.com`, Chromium, trace retained on failure |
| `evidence/playwright-output.txt` | Real green run captured against production |

## Run

```bash
npm install
npx playwright install chromium
npm test
```

The captured run passed 4/4 tests in 22.3 seconds. The spec uses seed `42`, so the formatting target is `release`, the paste marker is `PST-BB3D` and the clipboard token is `CLIP-B035` on every run.

## What the live checks prove

1. `seed 42 formats the target word and exposes it in serialized state` — `#ed-select-target` plus `#ed-bold` leaves `release` marked as bold inside `data-editor-state`; the assertion reads semantic blocks and segments rather than browser-specific `innerHTML`.
2. `seeded paste strips active markup differently in sanitize and preserve lanes` — the same seeded payload reaches the sanitize lane as plain text and the preserve lane as bold/italic/list structure; `<script>` never executes. A second fixed Word-like payload adds `mso-`/`<o:p>` contamination to the same pipeline.
3. `undo and redo cross the paste boundary without resurrecting dirty markup` — `Control+Z` returns the preserve editor to the exact pre-paste plain text and `Control+Y` restores the sanitized pasted content.
4. `clipboard denial feedback and paste-only normalization are machine-readable` — the simulated permission failure exposes `error/none`, while the paste-only input normalizes whitespace and blocks ordinary character input.

## Discriminating control

This harness is not green-only theater. At least these mutations must make it fail:

- If the paste pipeline stops stripping `<script>`, the second test fails on `window.qapPasteAttack` or on the stripped-tag oracle.
- If serialization stops exposing inline marks in `data-editor-state`, the first test fails on the `release` segment and `boldChars` contract.
- If undo stores the raw paste instead of the sanitized insertion, the third test fails because the pre-paste state or the redone clean structure no longer matches.
- If clipboard failures stop surfacing through `data-clipboard-feedback`, the fourth test fails immediately.

When verifying a local build of the playground, mutate one of those behaviors and rerun `npm test`; the expected failure is the evidence that the oracle is real.

## Limits

The live labs cover formatting, selection, paste, undo/redo and clipboard feedback. They do not replace backend persistence tests, real OS clipboard integration, mobile touch matrices, collaborative editing or screen reader passes. Those rows stay explicitly marked as manual, backend or vendor environments in the matrix.
