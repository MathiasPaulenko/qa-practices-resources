"""Generate the importable CSV and JSON password-reset test matrix."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

ROWS = [
  {
    "id": "TC-001",
    "title": "Registered email receives a canonical expiring reset email",
    "area": "Request and enumeration boundaries",
    "preconditions": "Verified local-password account exists; mailbox capture is available.",
    "test_data": "email=qa-tester@qapractices.test",
    "steps": [
      "POST /auth/reset-request with the registered email.",
      "Inspect the response and the newest password_reset mailbox message."
    ],
    "expected": "HTTP 200 with the generic acknowledgement; exactly one reset email is queued; its link uses the canonical auth origin, carries an opaque token and expiresInSeconds=900; the message never echoes the password.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock",
      "postman-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-002",
    "title": "Unknown email does not enumerate by response or timing",
    "area": "Request and enumeration boundaries",
    "preconditions": "One registered email and one syntactically valid unknown email.",
    "test_data": "registered=qa-tester@qapractices.test; unknown=unknown@qapractices.test; 20 paired samples",
    "steps": [
      "Send alternating reset requests for the registered and unknown emails.",
      "Compare status, body and median response time; inspect the mailbox/token store."
    ],
    "expected": "Status and body are identical; median timing delta stays within the local 25 ms contract budget; the unknown email produces no token and no mailbox row.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-003",
    "title": "Malformed email is rejected before token creation",
    "area": "Request and enumeration boundaries",
    "preconditions": "Reset endpoint reachable.",
    "test_data": "email=not-an-email",
    "steps": [
      "POST /auth/reset-request with a malformed email.",
      "Inspect response and mailbox state."
    ],
    "expected": "HTTP 400 with error=invalid_email; no reset token is created and no email is queued.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock",
      "postman-mock"
    ],
    "priority": "Medium"
  },
  {
    "id": "TC-004",
    "title": "Reset request rate limiting engages by account and source",
    "area": "Request and enumeration boundaries",
    "preconditions": "Rate-limit window configured; bypass header absent.",
    "test_data": "6 requests for qa-tester@qapractices.test inside 60 seconds",
    "steps": [
      "Send six reset requests for the same account inside the configured window.",
      "Inspect status sequence and throttling metadata."
    ],
    "expected": "The first five requests return HTTP 200; the sixth returns HTTP 429 with retry_after and an auditable rate-limit event.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-005",
    "title": "Valid token completes reset without auto-login and notifies the owner",
    "area": "Token lifecycle and abuse",
    "preconditions": "A fresh unused reset token exists.",
    "test_data": "newPassword=NewSecurePass456@",
    "steps": [
      "Open the newest reset link.",
      "Submit a compliant new password.",
      "Inspect reset response, session artifacts and owner notification."
    ],
    "expected": "Reset returns success; the token is consumed; no session cookie or authenticated state is created; a password_changed notice is queued without the raw token.",
    "execution": "backend-contract",
    "verified_in": [
      "playwright-playground",
      "pytest-mock",
      "postman-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-006",
    "title": "Expired token is rejected at the configured boundary",
    "area": "Token lifecycle and abuse",
    "preconditions": "A token whose age can be advanced beyond TTL in the test environment.",
    "test_data": "TTL=120 seconds in the playground; TTL=900 seconds in the backend fixture",
    "steps": [
      "Issue a token and age it beyond its expiry boundary.",
      "Open the link and attempt password completion."
    ],
    "expected": "The token is classified expired before the password form becomes usable; the password does not change and the failure is auditable.",
    "execution": "playground-verified",
    "verified_in": [
      "playwright-playground"
    ],
    "priority": "High"
  },
  {
    "id": "TC-007",
    "title": "Consumed token cannot be replayed",
    "area": "Token lifecycle and abuse",
    "preconditions": "One reset has already completed successfully.",
    "test_data": "same token; secondPassword=SecondSecurePass789#",
    "steps": [
      "Complete a reset with a valid token.",
      "Open or submit the same token again with a different password."
    ],
    "expected": "The first use succeeds; replay is rejected as consumed/invalid and the second password never becomes active.",
    "execution": "playground-verified",
    "verified_in": [
      "playwright-playground",
      "pytest-mock",
      "postman-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-008",
    "title": "Newer reset request supersedes older mailbox tokens",
    "area": "Token lifecycle and abuse",
    "preconditions": "Same account requests two resets in sequence.",
    "test_data": "two consecutive tokens for qa-tester@qapractices.test",
    "steps": [
      "Request a token, then request a second token for the same account.",
      "Try the older link, then the newest link."
    ],
    "expected": "Tokens differ; the older token is rejected as superseded; only the newest unconsumed token can complete the reset.",
    "execution": "playground-verified",
    "verified_in": [
      "playwright-playground",
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-009",
    "title": "Tampered or cross-account tokens fail uniformly",
    "area": "Token lifecycle and abuse",
    "preconditions": "A valid token for one account and a second account identifier.",
    "test_data": "valid token with one character changed; claimed email=mfa-user@qapractices.test",
    "steps": [
      "Submit the token with one character changed.",
      "Submit the untouched token while claiming another account.",
      "Submit the correct token/account pair as a control."
    ],
    "expected": "Tampering and cross-account use return the same invalid_token oracle; no password changes; the correct control succeeds.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-010",
    "title": "Online token guessing is throttled",
    "area": "Token lifecycle and abuse",
    "preconditions": "Token-confirm endpoint reachable from one test source.",
    "test_data": "11 invalid 64-character token guesses",
    "steps": [
      "Submit repeated invalid token guesses from the same source.",
      "Inspect the status sequence."
    ],
    "expected": "The first ten guesses return uniform HTTP 400; the eleventh returns HTTP 429 with retry metadata before brute force can continue.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-011",
    "title": "Tokens are opaque, unique and portable across devices",
    "area": "Token lifecycle and abuse",
    "preconditions": "Two reset emails can be captured; second browser/client available.",
    "test_data": "two consecutive tokens",
    "steps": [
      "Compare two consecutive token values.",
      "Request on one client and open/confirm from a fresh client without the original session."
    ],
    "expected": "Tokens are unique opaque 256-bit hex values, not sequential ids; the reset link is not tied to the requesting browser session.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "Medium"
  },
  {
    "id": "TC-012",
    "title": "Weak password is rejected without consuming the token",
    "area": "Password policy and form validation",
    "preconditions": "Fresh valid token presented.",
    "test_data": "password=weak",
    "steps": [
      "Submit a password that fails length, case, number and symbol rules.",
      "Correct the input and submit again with the same token."
    ],
    "expected": "The weak attempt returns password_rules/password_policy and changes nothing; the same still-valid token accepts the corrected compliant password.",
    "execution": "playground-verified",
    "verified_in": [
      "playwright-playground",
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-013",
    "title": "Current and recently used passwords are rejected",
    "area": "Password policy and form validation",
    "preconditions": "Current password and recent-history window known in the test fixture.",
    "test_data": "current=OldPass123!; recent window=5 passwords",
    "steps": [
      "Submit the current password as the new password.",
      "Rotate once, request a second token and try the previous password again."
    ],
    "expected": "Current and in-window historical passwords return password_reuse/same-password; a fresh compliant password succeeds.",
    "execution": "backend-contract",
    "verified_in": [
      "playwright-playground",
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-014",
    "title": "Password confirmation mismatch is atomic",
    "area": "Password policy and form validation",
    "preconditions": "Fresh valid token presented.",
    "test_data": "newPassword=NewSecurePass456@; confirmPassword=DifferentSecurePass000!",
    "steps": [
      "Submit mismatched new-password and confirmation values.",
      "Correct the confirmation and submit again."
    ],
    "expected": "Mismatch returns password_mismatch before any password mutation; the token remains usable and the corrected submission succeeds.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "Medium"
  },
  {
    "id": "TC-015",
    "title": "Password manager paste, keyboard and screen-reader flow remain usable",
    "area": "Password policy and form validation",
    "preconditions": "Real reset form in staging; keyboard-only and screen-reader passes.",
    "test_data": "password manager generated value; no mouse input",
    "steps": [
      "Paste or autofill a generated password; do not rely on manual typing.",
      "Complete the form using keyboard only and inspect labels, focus order and error announcements."
    ],
    "expected": "Paste/autofill is not blocked; every control has an accessible name; policy errors are focusable/announced and autocomplete=new-password is preserved.",
    "execution": "manual-ux",
    "verified_in": [
      "manual-browser"
    ],
    "priority": "Medium"
  },
  {
    "id": "TC-016",
    "title": "New password signs in and old password dies",
    "area": "Post-reset account state",
    "preconditions": "Reset completed successfully.",
    "test_data": "old=OldPass123!; new=NewSecurePass456@",
    "steps": [
      "Try to sign in with the old password.",
      "Try to sign in with the new password."
    ],
    "expected": "Old password returns the normal invalid-credential response; new password succeeds. The two outcomes are atomic, not eventually consistent.",
    "execution": "playground-verified",
    "verified_in": [
      "playwright-playground",
      "pytest-mock",
      "postman-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-017",
    "title": "Existing sessions, remembered devices and API tokens are invalidated",
    "area": "Post-reset account state",
    "preconditions": "Account has an active browser session and bearer/API token before reset.",
    "test_data": "session cookie plus api_token captured before reset",
    "steps": [
      "Verify both pre-reset artifacts access a protected resource.",
      "Complete the reset and retry both artifacts; perform a fresh login as control."
    ],
    "expected": "Pre-reset session and API token return HTTP 401 after the password change, or the product has an explicit documented exception; fresh login succeeds. In the playground the existing session discovers invalidation on the next interaction.",
    "execution": "backend-contract",
    "verified_in": [
      "playwright-playground",
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-018",
    "title": "Reset does not bypass MFA enrollment",
    "area": "Post-reset account state",
    "preconditions": "Account has MFA enabled.",
    "test_data": "email=mfa-user@qapractices.test; valid reset token; second factor required at login",
    "steps": [
      "Complete a password reset for the MFA-enabled account.",
      "Attempt login with only the new password, then with the second factor."
    ],
    "expected": "Password-only login returns mfa_required/HTTP 202 and no full session; supplying the valid second factor succeeds. Recovery and provider-specific MFA cases stay in the 2FA resource.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-019",
    "title": "SSO-only account does not gain a parallel local password",
    "area": "Post-reset account state",
    "preconditions": "Account is federated/SSO-only and has no local password credential.",
    "test_data": "email=sso-user@qapractices.test",
    "steps": [
      "Request a reset for the SSO-only account.",
      "Inspect externally visible response, mailbox/token store and policy audit event."
    ],
    "expected": "The response remains generic; no local reset token or password credential is created; the SSO routing/policy decision is logged for operators.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "Medium"
  },
  {
    "id": "TC-020",
    "title": "Email provider failure stays neutral, retryable and auditable",
    "area": "Delivery, audit and failure modes",
    "preconditions": "Account whose provider send fails in the fixture.",
    "test_data": "email=mailfail@qapractices.test",
    "steps": [
      "POST /auth/reset-request for the failure-injected account.",
      "Inspect response, mailbox and audit events."
    ],
    "expected": "The user-facing response remains the generic HTTP 200; no reset email is queued; a reset_email_failed event records retryScheduled=true without raw secrets.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-021",
    "title": "Hostile Host or forwarded host cannot poison the reset link",
    "area": "Delivery, audit and failure modes",
    "preconditions": "Proxy or test client can override Host and X-Forwarded-Host.",
    "test_data": "Host=attacker-controlled.invalid; X-Forwarded-Host=attacker-controlled.invalid",
    "steps": [
      "Request a reset while sending attacker-controlled host headers.",
      "Inspect the generated mailbox link."
    ],
    "expected": "The user-facing response stays generic; the generated link still uses the canonical auth origin and never contains the attacker host.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock",
      "postman-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-022",
    "title": "Attacker-controlled returnTo is not reflected into the link",
    "area": "Delivery, audit and failure modes",
    "preconditions": "Reset request accepts or tolerates a returnTo/next-style field.",
    "test_data": "returnTo=https://evil.invalid/account-takeover",
    "steps": [
      "Send a reset request containing an external returnTo value.",
      "Inspect the generated reset URL query string."
    ],
    "expected": "The external target is absent; no attacker-controlled next parameter is added; the canonical token URL is unchanged.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock"
    ],
    "priority": "High"
  },
  {
    "id": "TC-023",
    "title": "Reset URL does not leak the token through Referer or analytics",
    "area": "Delivery, audit and failure modes",
    "preconditions": "Reset page can load in a browser with a proxy or tag inspection.",
    "test_data": "tokenized reset URL; external image or analytics pixel",
    "steps": [
      "Open the tokenized reset URL through OWASP ZAP 2.15 or Burp Suite 2024.x.",
      "Inspect third-party subresource and analytics requests; verify the page Referrer-Policy."
    ],
    "expected": "The reset page sends Referrer-Policy no-referrer, same-origin or strict-origin; no outbound request contains the token in Referer, query parameters or analytics payloads.",
    "execution": "manual-interception",
    "verified_in": [
      "pytest-mock",
      "manual-proxy"
    ],
    "priority": "High"
  },
  {
    "id": "TC-024",
    "title": "Audit log records lifecycle outcomes without raw secrets",
    "area": "Delivery, audit and failure modes",
    "preconditions": "Security audit log or equivalent event stream is queryable.",
    "test_data": "one invalid token attempt plus one successful reset",
    "steps": [
      "Trigger request, rejection, success and owner-notification events.",
      "Query the audit stream and search for raw token, password and email values."
    ],
    "expected": "reset_request, reset_confirm_rejected, reset_confirm_success and notification events exist with reason/outcome metadata; raw tokens, passwords and email addresses do not appear.",
    "execution": "backend-contract",
    "verified_in": [
      "pytest-mock",
      "postman-mock"
    ],
    "priority": "High"
  }
]

FIELDS = [
    "id",
    "title",
    "area",
    "preconditions",
    "test_data",
    "steps",
    "expected",
    "execution",
    "verified_in",
    "priority",
]


def csv_row(row: dict) -> dict:
    return {
        **row,
        "steps": " | ".join(row["steps"]),
        "verified_in": ";".join(row["verified_in"]),
    }


def main() -> None:
    csv_path = ROOT / "password-reset-test-cases.csv"
    json_path = ROOT / "password-reset-test-cases.json"

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in ROWS:
            writer.writerow(csv_row(row))

    payload = {
        "schemaVersion": 1,
        "artifactType": "password-reset-test-case-matrix",
        "caseCount": len(ROWS),
        "executionLabels": {
            "playground-verified": "The core behavior is executable in the live seeded playground.",
            "backend-contract": "The oracle belongs to the server/backend and is demonstrated against the included mock contract.",
            "manual-interception": "A browser proxy or manual interception pass is required for complete verification.",
            "manual-ux": "Human browser/assistive-technology verification is required.",
        },
        "cases": ROWS,
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {csv_path} and {json_path} for {len(ROWS)} cases")


if __name__ == "__main__":
    main()
