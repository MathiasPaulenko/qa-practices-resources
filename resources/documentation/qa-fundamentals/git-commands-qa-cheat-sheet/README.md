# Git Commands Cheat Sheet for QA — Companion

Runnable evidence for the [Git Commands Cheat Sheet for QA](https://qapractices.com/documentation/git-commands-qa-cheat-sheet/) on QAPractices.com.

The scripts build a deterministic fixture repository that tells a QA story: `v1.0.0` shipped correct checkout math, a refactor between the two releases silently dropped the discount step, and `v2.0.0` shipped with the regression. Two extra branches tell the force-push story: `pr-42` is the pull request exactly as the tester fetched it (based on `v1.0.0`), and `pr-42-v2` is the same PR after the author rebased onto the moved main and adjusted one patch mid-rebase. Committer and author dates are pinned, so the commit hashes — and the transcripts derived from them — reproduce byte for byte.

## Contents

| File | What it is |
|---|---|
| `build-fixture-repo.sh` | Creates the fixture repo: 8 commits, two annotated tags, one seeded regression |
| `check.sh` | The bisect check: exit 0 when the checkout math is correct, 1 when broken |
| `run-demo.sh` | Builds the fixture in a temp dir and captures the four transcripts in `outputs/` |
| `verify-outputs.sh` | Regenerates everything and diffs against the versioned transcripts |
| `outputs/release-scope.txt` | `git log`/`git diff` between `v1.0.0` and `v2.0.0` — the release-scoping workflow |
| `outputs/bisect-run-transcript.txt` | Full `git bisect run` session isolating the bad commit in two automated checks |
| `outputs/reflog-recovery.txt` | `git reflog` recovering a commit destroyed by `git reset --hard` |
| `outputs/range-diff.txt` | `git range-diff` comparing the tested PR branch against its force-pushed rebase — the retest-scope workflow |

## Usage

```bash
bash run-demo.sh        # rebuilds the fixture and writes outputs/
bash verify-outputs.sh  # prints "outputs verified: all four transcripts reproduce byte for byte"
```

To explore the fixture by hand, build it somewhere and move in:

```bash
bash build-fixture-repo.sh /tmp/checkout-fixture
cd /tmp/checkout-fixture
cp /path/to/check.sh ./check.sh   # untracked on purpose: survives bisect checkouts
git bisect start && git bisect bad v2.0.0 && git bisect good v1.0.0
git bisect run bash ./check.sh
git bisect reset

# the force-push story:
git range-diff pr-42...pr-42-v2
```

The untracked `check.sh` copy is a real practitioner detail: bisect checks out
each candidate commit, but untracked files stay in the working tree, so the
check script itself does not need to exist in the repo's history.

## Canonical environment

The transcripts were captured with git 2.56.0 and GNU bash 5.3 on Git Bash for
Windows. The hashes are stable anywhere because every date is pinned, but the
exact wording of some messages (`ls` errors, bisect step counts) can vary with
the platform. `verify-outputs.sh` warns by diffing, not by gating: treat a
wording-only diff as an environment difference, and any structural diff as real
evidence drift.

## Discriminating case

`bisect-run-transcript.txt` must end with the commit `Refactor total
calculation into steps` as the first bad commit. To sabotage: edit
`build-fixture-repo.sh` so the refactor keeps the discount line
(`net=$(( subtotal * (100 - discount_pct) / 100 ))`) — no bad commit then
exists in the range, the transcript diverges and `verify-outputs.sh` fails.
That is the negative control that keeps the evidence honest.
