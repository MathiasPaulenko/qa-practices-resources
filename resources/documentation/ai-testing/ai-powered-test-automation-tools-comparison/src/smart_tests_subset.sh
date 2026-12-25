#!/usr/bin/env bash
# CloudBees Smart Tests predictive test selection (the product formerly
# known as Launchable — the CLI is `smart-tests`, not `launchable`).
#
# Requires: pip install smart-tests  (Python 3.13+) and SMART_TESTS_TOKEN set.
# The workflow is mandatory since the CLI update: record build, then record
# session, then subset/record tests against that session via --session.
#
# Usage: bash smart_tests_subset.sh <build_name> <test_suite> <target>

set -euo pipefail

BUILD_NAME="${1:-$(date +%Y%m%d-%H%M%S)}"
TEST_SUITE="${2:-pytest}"
TARGET="${3:-30%}"

echo "=== CloudBees Smart Tests predictive selection ==="
echo "Build: $BUILD_NAME · Suite: $TEST_SUITE · Target: $TARGET"

# 1. Record the build first — needs a full git clone (fetch-depth: 0 in CI).
smart-tests record build --build "$BUILD_NAME" --source .

# 2. Create the test session and capture its name for later commands.
smart-tests record session --build "$BUILD_NAME" --test-suite "$TEST_SUITE" > session.txt

# 3. Ask for the most relevant subset for this change. The output is a
#    filtered test list you feed to your own runner — Smart Tests never
#    executes your tests.
find tests -name 'test_*.py' | grep -v tests/data > test_list.txt
smart-tests subset --target "$TARGET" --session @session.txt pytest < test_list.txt > subset.txt

# 4. Run only the selected subset with your normal runner.
pytest "$(cat subset.txt)"

# 5. Record the results against the same session so the model keeps learning.
smart-tests record tests --session @session.txt pytest reports/

echo "Done. Keep a periodic full-suite run: subsets are a bet, not a proof."
