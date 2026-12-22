# Completed Sample — NVDA Run on ShopLane Login Form

## Script Metadata

| Field | Value |
|---|---|
| Screen reader + version | NVDA 2024.4 |
| Browser + version | Chrome 131 |
| OS | Windows 11 |
| Page/feature under test | Login page, checkout app "ShopLane" |
| Tester | A. Ruiz |
| Date | 2026-11-14 |

## Test Cases

| ID | Component | Action (keystrokes) | Expected announcement | Actual | Result | Defect |
|---|---|---|---|---|---|---|
| SR-01 | Page title | `Ctrl + Home`, `Insert + T` | "Sign in — ShopLane" | "Sign in — ShopLane" | Pass | — |
| SR-02 | Email field | `F` (next form field) | "Email address, edit, required" | "Edit, required" — no label spoken | Fail | A11Y-77 |
| SR-03 | Password field | `Tab` | "Password, edit, required" | "Password, edit, required" | Pass | — |
| SR-04 | Sign-in button | `Tab` | "Sign in, button" | "Sign in, button" | Pass | — |
| SR-05 | Error toast on bad credentials | Submit → wait | "Error: invalid email or password, alert" | Silence — toast not announced | Fail | A11Y-78 |
| SR-06 | Footer landmark | `D` to contentinfo | "content info landmark" | "content info landmark" | Pass | — |

## Severity and WCAG Mapping

| Finding | WCAG criterion | Severity | Notes |
|---|---|---|---|
| SR-02 email field unlabeled | 3.3.2 Labels or Instructions | High | `aria-label` absent on the input; placeholder not announced as name |
| SR-05 error toast silent | 4.1.3 Status Messages | Medium | `role="alert"` missing on the toast container |

## Run Summary

| Field | Value |
|---|---|
| Cases executed | 6 |
| Passed | 4 |
| Failed | 2 |
| New defects filed | 2 (A11Y-77, A11Y-78) |
| Re-verified defects | 0 |
| Blockers for next run | None |
