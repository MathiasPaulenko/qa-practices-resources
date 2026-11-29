# File Upload Validation Test Cases Companion

Runnable validation harness for [File Upload Validation Test Cases: Boundary](https://qapractices.com/test-cases/file-upload-validation-test-cases/).

The harness implements the validation contract used in the article: JPEG, PNG and PDF uploads up to 10 MiB, at most five files per batch, filename safety checks, MIME/extension agreement, magic-byte inspection and basic structural validation. It is intentionally small and dependency-free so the boundary cases are easy to inspect.

## Requirements

- Node.js 22 or newer. The tests use the built-in `node:test` runner; there are no npm dependencies.

## Run the harness

```bash
npm test
```

The command creates the fixture files and runs the validation tests. Expected result: all tests pass.

## Validate one fixture manually

```bash
node validate-upload.js fixtures/photo.jpg --max-bytes 10485760
```

A valid file prints a JSON object with `accepted: true`. A rejected file prints the same shape with machine-readable entries in `errors` and exits with status 1.

## Files

| File | Purpose |
|---|---|
| `create-fixtures.js` | Generates valid, empty, oversized, disguised and truncated fixture files. |
| `validate-upload.js` | Implements the reference validation contract and a small CLI. |
| `validate-upload.test.js` | Node.js tests for positive, negative and boundary scenarios. |
| `fixtures/` | Generated binary fixtures; safe test data only. |

These fixtures are synthetic. They do not include real malware. The `evil.jpg` file only starts with MZ bytes to prove that content inspection does not trust the extension.
