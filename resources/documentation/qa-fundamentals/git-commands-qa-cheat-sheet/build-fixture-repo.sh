#!/usr/bin/env bash
# build-fixture-repo.sh TARGET_DIR — creates a deterministic git repo that tells
# a QA story: v1.0.0 shipped correct checkout math, a refactor between v1.0.0 and
# v2.0.0 silently dropped the discount step, and v2.0.0 shipped with the bug.
# All author/committer dates are fixed so commit hashes are stable between runs.
set -euo pipefail

target="$1"
git init -q -b main "$target"
cd "$target"
git config user.name "QA Fixture"
git config user.email "qa-fixture@localhost"
git config core.autocrlf false
git config commit.gpgsign false
git config color.ui false
git config advice.detachedHead false

base_epoch=1735689600  # 2025-01-01T00:00:00Z

commit() {
  # commit HOURS_OFFSET MESSAGE — stages the working tree and commits with a fixed date
  local hours="$1" msg="$2" ts
  ts=$(( base_epoch + hours * 3600 ))
  git add -A
  GIT_AUTHOR_DATE="@$ts +0000" GIT_COMMITTER_DATE="@$ts +0000" git commit -q -m "$msg"
}

tag() {
  # tag HOURS_OFFSET NAME MESSAGE
  local hours="$1" name="$2" msg="$3" ts
  ts=$(( base_epoch + hours * 3600 ))
  GIT_COMMITTER_DATE="@$ts +0000" git tag -a "$name" -m "$msg"
}

# --- commit 1: initial calculator, tax only -------------------------------
mkdir -p src tests data
cat > src/calc.sh <<'EOF'
#!/usr/bin/env bash
# calc.sh SUBTOTAL_CENTS [TAX_PCT] — prints the checkout total in cents
subtotal=$1
tax_pct=${2:-20}
echo $(( subtotal * (100 + tax_pct) / 100 ))
EOF
cat > tests/run.sh <<'EOF'
#!/usr/bin/env bash
# run.sh — checkout regression checks. Exit 0 when the math is right, 1 when not.
set -u
fail=0
check() {
  if [ "$2" != "$3" ]; then
    echo "FAIL: $1 — got $2, want $3" >&2
    fail=1
  fi
}
check "10000 cents, default tax" "$(bash src/calc.sh 10000)" 12000
[ "$fail" -eq 0 ] && echo "all checks passed"
exit "$fail"
EOF
cat > README.md <<'EOF'
# checkout-fixture

Tiny checkout calculator used to practice git bisect, release diffs and reflog.
EOF
commit 0 "Add checkout calculator with tax"

# --- commit 2: flat-rate shipping ------------------------------------------
cat > src/shipping.sh <<'EOF'
#!/usr/bin/env bash
# shipping.sh SUBTOTAL_CENTS — shipping cost in cents
echo 499
EOF
cat > tests/run.sh <<'EOF'
#!/usr/bin/env bash
# run.sh — checkout regression checks. Exit 0 when the math is right, 1 when not.
set -u
fail=0
check() {
  if [ "$2" != "$3" ]; then
    echo "FAIL: $1 — got $2, want $3" >&2
    fail=1
  fi
}
check "10000 cents, default tax" "$(bash src/calc.sh 10000)" 12000
check "flat-rate shipping" "$(bash src/shipping.sh 10000)" 499
[ "$fail" -eq 0 ] && echo "all checks passed"
exit "$fail"
EOF
commit 1 "Add flat-rate shipping"

# --- commit 3: discount support (correct) -----------------------------------
cat > src/calc.sh <<'EOF'
#!/usr/bin/env bash
# calc.sh SUBTOTAL_CENTS [DISCOUNT_PCT] [TAX_PCT] — total in cents, discount before tax
subtotal=$1
discount_pct=${2:-0}
tax_pct=${3:-20}
after_discount=$(( subtotal * (100 - discount_pct) / 100 ))
echo $(( after_discount * (100 + tax_pct) / 100 ))
EOF
cat > tests/run.sh <<'EOF'
#!/usr/bin/env bash
# run.sh — checkout regression checks. Exit 0 when the math is right, 1 when not.
set -u
fail=0
check() {
  if [ "$2" != "$3" ]; then
    echo "FAIL: $1 — got $2, want $3" >&2
    fail=1
  fi
}
check "10000 cents, default tax" "$(bash src/calc.sh 10000)" 12000
check "flat-rate shipping" "$(bash src/shipping.sh 10000)" 499
check "10000 cents, 10% discount, 20% tax" "$(bash src/calc.sh 10000 10 20)" 10800
[ "$fail" -eq 0 ] && echo "all checks passed"
exit "$fail"
EOF
commit 2 "Add discount percentage support"

# --- commit 4: edge-case coverage -------------------------------------------
cat > tests/run.sh <<'EOF'
#!/usr/bin/env bash
# run.sh — checkout regression checks. Exit 0 when the math is right, 1 when not.
set -u
fail=0
check() {
  if [ "$2" != "$3" ]; then
    echo "FAIL: $1 — got $2, want $3" >&2
    fail=1
  fi
}
check "10000 cents, default tax" "$(bash src/calc.sh 10000)" 12000
check "flat-rate shipping" "$(bash src/shipping.sh 10000)" 499
check "10000 cents, 10% discount, 20% tax" "$(bash src/calc.sh 10000 10 20)" 10800
check "0% discount keeps the net amount" "$(bash src/calc.sh 10000 0 20)" 12000
check "100% discount zeroes the total" "$(bash src/calc.sh 10000 100 20)" 0
[ "$fail" -eq 0 ] && echo "all checks passed"
exit "$fail"
EOF
commit 3 "Cover discount edge cases in tests"

# --- v1.0.0: the last known good release ------------------------------------
tag 4 v1.0.0 "Release 1.0.0"

# --- commit 5: THE BAD COMMIT — refactor drops the discount step ------------
cat > src/calc.sh <<'EOF'
#!/usr/bin/env bash
# calc.sh SUBTOTAL_CENTS [DISCOUNT_PCT] [TAX_PCT] — total in cents, computed in steps
subtotal=$1
discount_pct=${2:-0}
tax_pct=${3:-20}
# step 1: net amount
net=$subtotal
# step 2: apply tax
echo $(( net * (100 + tax_pct) / 100 ))
EOF
commit 5 "Refactor total calculation into steps"

# --- commit 6: coupon fixtures ------------------------------------------------
cat > data/coupons.txt <<'EOF'
SAVE10 10
SAVE20 20
WELCOME 5
EOF
cat > src/coupons.sh <<'EOF'
#!/usr/bin/env bash
# coupons.sh CODE — prints the discount percentage for a coupon code, empty if unknown
code=$1
awk -v c="$code" '$1 == c { print $2 }' data/coupons.txt
EOF
commit 6 "Add coupon code fixtures"

# --- commit 7: tiered shipping -----------------------------------------------
cat > src/shipping.sh <<'EOF'
#!/usr/bin/env bash
# shipping.sh SUBTOTAL_CENTS — tiered shipping cost in cents, free over 20000
subtotal=$1
if [ "$subtotal" -ge 20000 ]; then
  echo 0
else
  echo 499
fi
EOF
cat > tests/run.sh <<'EOF'
#!/usr/bin/env bash
# run.sh — checkout regression checks. Exit 0 when the math is right, 1 when not.
set -u
fail=0
check() {
  if [ "$2" != "$3" ]; then
    echo "FAIL: $1 — got $2, want $3" >&2
    fail=1
  fi
}
check "10000 cents, default tax" "$(bash src/calc.sh 10000)" 12000
check "shipping under the free threshold" "$(bash src/shipping.sh 10000)" 499
check "shipping over the free threshold" "$(bash src/shipping.sh 25000)" 0
check "10000 cents, 10% discount, 20% tax" "$(bash src/calc.sh 10000 10 20)" 10800
check "0% discount keeps the net amount" "$(bash src/calc.sh 10000 0 20)" 12000
check "100% discount zeroes the total" "$(bash src/calc.sh 10000 100 20)" 0
[ "$fail" -eq 0 ] && echo "all checks passed"
exit "$fail"
EOF
commit 7 "Tiered shipping rates"

# --- commit 8: docs ------------------------------------------------------------
cat > README.md <<'EOF'
# checkout-fixture

Tiny checkout calculator used to practice git bisect, release diffs and reflog.

- `src/calc.sh` computes the order total in cents: discount first, then tax.
- `src/shipping.sh` prices shipping in tiers; free over 20000 cents.
- `src/coupons.sh` resolves a coupon code to its discount percentage.
- `tests/run.sh` is the regression gate: exit 0 means the math is right.
EOF
commit 8 "Document the checkout flow in the README"

# --- v2.0.0: ships with the regression -----------------------------------------
tag 9 v2.0.0 "Release 2.0.0"

# --- pr-42 force-push scenario for git range-diff -----------------------------
# The tester fetched pr-42 yesterday, when it was based on v1.0.0. Overnight the
# author rebased onto the moved main and adjusted one patch: pr-42-v2 is the new
# state of the same PR. Both branches are built with plumbing (commit-tree over
# a scratch index) so HEAD never moves: the HEAD reflog keeps only main-line
# entries, which the reflog demo transcript depends on.

scratch_index=".git/scratch-index"

# branch_commit BASE HOURS_AUTHOR HOURS_COMMITTER MESSAGE — commits the current
# working-tree state of the PR files on top of BASE without moving HEAD. Prints
# the new commit hash. Files must be staged explicitly with branch_add first.
branch_add() {
  GIT_INDEX_FILE="$scratch_index" git add "$@"
}
branch_commit() {
  local base="$1" ahours="$2" chours="$3" msg="$4" tree ats cts
  tree="$(GIT_INDEX_FILE="$scratch_index" git write-tree)"
  ats=$(( base_epoch + ahours * 3600 ))
  cts=$(( base_epoch + chours * 3600 ))
  GIT_AUTHOR_DATE="@$ats +0000" GIT_COMMITTER_DATE="@$cts +0000" \
    git commit-tree "$tree" -p "$base" -m "$msg"
}
load_base() {
  rm -f "$scratch_index"
  GIT_INDEX_FILE="$scratch_index" git read-tree "$1"
}

write_giftwrap_v1() {
  cat > src/giftwrap.sh <<'EOF'
#!/usr/bin/env bash
# giftwrap.sh SUBTOTAL_CENTS — gift wrap price in cents for the order
# flat rate per box size until the pricing matrix lands in data/giftwrap.txt
subtotal=$1
echo 250
EOF
  cat > data/giftwrap.txt <<'EOF'
# gift wrap pricing matrix — cents per box size
# reviewed by the checkout team in the v2.0 cycle
small-box       250
medium-box      350
large-box       450
oversize        600
ribbon          50
tissue-paper    30
card-plain      0
card-premium    120
fragile-sticker 0
EOF
  cat > tests/giftwrap.sh <<'EOF'
#!/usr/bin/env bash
# giftwrap.sh edge cases — run alongside tests/run.sh while the PR is open
out="$(bash src/giftwrap.sh 10000)"
if [ "$out" != "250" ]; then
  echo "FAIL: flat gift wrap rate — got $out, want 250" >&2
  exit 1
fi
echo "gift wrap checks passed"
EOF
}

write_giftwrap_v1

# pr-42: the branch exactly as the tester fetched it, based on v1.0.0
load_base "v1.0.0^{}"
branch_add src/giftwrap.sh
c1="$(branch_commit "v1.0.0^{}" 20 20 "Add gift wrap pricing")"
load_base "$c1"
branch_add src/giftwrap.sh data/giftwrap.txt
c2="$(branch_commit "$c1" 21 21 "Add gift wrap fixtures")"
load_base "$c2"
branch_add src/giftwrap.sh data/giftwrap.txt tests/giftwrap.sh
c3="$(branch_commit "$c2" 22 22 "Cover gift wrap edge cases")"
git branch -f pr-42 "$c3"

# pr-42-v2: the force-pushed state — same patches rebased onto the moved main,
# except the fixture matrix, which the author adjusted mid-rebase. Author dates
# survive the rebase; committer dates move to the push night.
cat > data/giftwrap.txt <<'EOF'
# gift wrap pricing matrix — cents per box size
# reviewed by the checkout team in the v2.0 cycle
small-box       250
medium-box      399
large-box       450
oversize        600
ribbon          50
tissue-paper    30
card-plain      0
card-premium    120
fragile-sticker 0
EOF

load_base "v2.0.0^{}"
branch_add src/giftwrap.sh
d1="$(branch_commit "v2.0.0^{}" 20 30 "Add gift wrap pricing")"
load_base "$d1"
branch_add src/giftwrap.sh data/giftwrap.txt
d2="$(branch_commit "$d1" 21 31 "Add gift wrap fixtures")"
# the matrix change must not leak into the third commit's tree beyond itself
load_base "$d2"
branch_add src/giftwrap.sh data/giftwrap.txt tests/giftwrap.sh
d3="$(branch_commit "$d2" 22 32 "Cover gift wrap edge cases")"
git branch -f pr-42-v2 "$d3"

# restore the main working tree exactly: the PR files were never tracked there
rm -f src/giftwrap.sh data/giftwrap.txt tests/giftwrap.sh "$scratch_index"

echo "fixture ready at $target"
