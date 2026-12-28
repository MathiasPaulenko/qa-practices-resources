# Race Conditions Testing — Runnable Java Reproduction Pack

Companion code for [Race Condition Testing: Reproduce Bugs Before Production](https://qapractices.com/documentation/race-conditions-testing/) on QAPractices.

Plain Java 17+, zero dependencies — `javac` and `java` are all you need.

## What is inside

| File | What it shows |
|------|---------------|
| `java/UnsafeInventory.java` | Check-then-act race: `stock > 0` and `stock--` are not atomic. `Thread.yield()` widens the race window for the stress run. |
| `java/SafeInventory.java` | Same inventory contract made atomic with `AtomicInteger.compareAndSet`. |
| `java/RaceDemo.java` | Lost-update counter and two-buyer oversell experiment, both behind a ready latch plus start gate. Modes: `unsafe`, `inventory-safe`, `safe`, `csv`. |
| `java/RaceDemoTest.java` | Zero-dependency regression check for the evidence pack. |
| `scripts/generate-evidence.py` | Rebuilds the outputs, CSVs and SVG charts; `--render-only` redraws variability and mode-comparison evidence without rerunning Java. |
| `evidence/` | Versioned outputs from the measured run cited by the guide. |

## Run it

```bash
cd java
javac *.java
java RaceDemo unsafe
java RaceDemo inventory-safe
java RaceDemo safe
```

The unsafe run should show a counter below 400,000 and usually some oversell rounds. The exact counts move with the scheduler — that variability is the lesson. The safe run must preserve all 400,000 increments and must not oversell.

`inventory-safe` is the deliberate partial fix: the inventory invariant holds, but the independent counter still loses updates. Replacing one shared variable never fixes another one by accident.

## Regression check

```bash
cd java
javac *.java
java RaceDemoTest
```

Expected shape:

```text
PASS safe counter=400000/400000 oversells=0; unsafe counter=... lost=... oversells=...
```

The unsafe branch is the discrimination case. If someone accidentally makes `UnsafeCounter` atomic, this test fails because the pack no longer demonstrates the race it is supposed to expose. The safe branch proves that the same workload passes when both operations are atomic.

## Regenerate the cited evidence

From this directory:

```bash
python scripts/generate-evidence.py --render-only
```

`--render-only` redraws the SVG charts byte-identically from the versioned outputs and rebuilds `mode-comparison.csv` without rerunning Java. Omit the flag to measure a fresh run; the script then compiles the Java files into a temporary directory and rewrites:

- `evidence/unsafe-output.txt`
- `evidence/inventory-safe-output.txt`
- `evidence/safe-output.txt`
- `evidence/variability-runs.csv`
- `evidence/mode-comparison.csv`
- `evidence/lost-update-variability.svg`
- `evidence/lost-update-variability-mobile.svg`
- `evidence/race-mode-comparison.svg`
- `evidence/race-mode-comparison-mobile.svg`

The CSV intentionally has no timestamp: the artifact records one measured run, not a rolling log.

## Related resource

- [Race Condition Testing: Reproduce Bugs Before Production](https://qapractices.com/documentation/race-conditions-testing/) — the reproduction strategy, oracle comparison, CI policy and async UI lab that this Java pack supports.

## Reproducing vs canonical evidence

By default the output lands in `runs/<timestamp>/` instead of overwriting `evidence/` — the versioned evidence is the canonical record the site cites, and reproduction never touches it. After writing, the script prints a comparison of the fresh run against the canonical evidence (byte equality where the artifact is deterministic, key fields where it is measurement data). Rewriting the canonical evidence is a maintenance operation and requires the explicit `--write-canonical` flag.
