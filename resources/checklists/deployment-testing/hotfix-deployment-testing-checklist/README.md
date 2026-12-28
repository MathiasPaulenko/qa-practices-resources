# Hotfix Deployment Testing Checklist — Companion

Runnable companion for the [Hotfix Deployment Testing Checklist](https://qapractices.com/checklists/hotfix-deployment-testing-checklist) resource.

The scripts cover the two hotfix checks that are easiest to get wrong under pressure: whether the branch really contains only the agreed fix, and whether production is really serving the version you just deployed. The harness includes negative controls because a verifier that cannot fail is decoration.

## Files

| File | Contents |
|---|---|
| `checklist-items.csv` | The 71 checklist items with area, risk and gate, ready to import into an incident ticket or spreadsheet |
| `scripts/hotfix-scope-check.sh` | Git scope guard for a hotfix branch: correct base, at least one fix commit, commit count and file count within explicit limits |
| `scripts/post-deploy-verify.sh` | curl + Node verifier that the endpoint responds, reports the expected `version` and stays inside the latency limit you pass |
| `mock-health-server.mjs` | Deterministic local health server used to test pass, wrong-version, missing-version and slow-response cases |
| `verify-companion.sh` | Builds git fixtures, runs both scripts, and diffs every output byte for byte against the versioned transcripts |
| `evidence/hotfix-scope-*.txt` | Expected scope-guard transcripts for clean, zero-commit, multi-commit, scope-creep and wrong-base branches |
| `evidence/post-deploy-verify-*.txt` | Expected post-deploy transcripts for pass, wrong version, missing version and slow response |

## Usage

Run the scope guard with the repository being reviewed as the working directory. Copy `scripts/hotfix-scope-check.sh` into that repository or invoke it by absolute path from this companion checkout. The strict default is one commit; use explicit limits when a narrow fix legitimately needs more than one commit or file.

```bash
cd /path/to/target-repo
/path/to/companion/scripts/hotfix-scope-check.sh v1.2.3 hotfix/1.2.4 --max-commits 1 --max-files 1
```

Run the deploy verifier against your own health endpoint. The third argument is a latency ceiling in milliseconds, not a universal rollback threshold.

```bash
./scripts/post-deploy-verify.sh https://api.yourdomain.com/health 1.2.4-hotfix 500
```

Run the local verification harness before trusting script changes:

```bash
./verify-companion.sh
```

The harness creates temporary git repositories, starts the mock server and expects the output to match `evidence/` exactly. `CAPTURE_EVIDENCE=1 ./verify-companion.sh` refreshes those transcripts when an intentional output change is made; review the diff before keeping it.

## Requirements

- `bash`
- `git` for the scope guard
- `curl` and Node.js for the deploy verifier

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | All checks pass |
| 1 | Usage error, missing ref or endpoint unreachable |
| 2 | Verification failed — treat it as deploy evidence, not as a script bug |

Site resource: [qapractices.com/checklists/hotfix-deployment-testing-checklist](https://qapractices.com/checklists/hotfix-deployment-testing-checklist)
