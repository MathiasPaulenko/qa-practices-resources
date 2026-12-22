# Sample OWASP Test Report

### 1. Executive Summary

Between 2026-11-03 and 2026-11-07 we tested the `shop.example` REST API (staging) against the OWASP Top 10:2021. We found 1 Critical, 1 High, 2 Medium and 1 Low issue. The Critical finding — SQL injection in the order search — exposes the full customer table and requires immediate patching.

### 4. Findings Summary

| ID | Finding | OWASP Top 10:2021 | CVSS 3.1 | Status |
|---|---|---|---|---|
| F-01 | SQL injection in `/api/v2/orders?status=` | A03:2021 Injection | 9.8 | Fixed, retest passed |
| F-02 | Order objects accessible via IDOR | A01:2021 Broken Access Control | 6.5 | Fixed, retest scheduled |
| F-03 | Verbose error stack traces | A05:2021 Security Misconfiguration | 5.3 | Open |
| F-04 | JWT `alg=none` accepted | A07:2021 AuthN Failures | 7.4 | Open |

### 5. Detailed Findings

#### F-01: SQL injection in order status filter

- **OWASP Category:** A03:2021 Injection
- **CVSS 3.1:** 9.8 — `CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H`
- **Affected asset:** `GET /api/v2/orders?status={value}`
- **Description:** The `status` parameter is concatenated into the SQL query without parameterization. Confirmed with the payload `' OR 1=1--`, which returned all orders regardless of the caller's account.
- **Evidence:** Request `GET /api/v2/orders?status='%20OR%201=1--` returned 200 with 4,812 rows (baseline: 12). Time-based blind confirmation: `' OR SLEEP(5)--` delayed the response by 5.02s.
- **Impact:** Full read of the orders table — customer names, addresses, purchase history. Write access not confirmed but cannot be excluded.
- **Remediation:** Replace string concatenation with a parameterized query binding `status` as a typed enum (`pending|paid|shipped|cancelled`). Reject unknown values with 400 before the query runs.
- **References:** [OWASP SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html), CWE-89

#### F-02: Insecure direct object reference on order detail

- **OWASP Category:** A01:2021 Broken Access Control
- **CVSS 3.1:** 6.5 — `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N`
- **Affected asset:** `GET /api/v2/orders/{orderId}`
- **Description:** Any authenticated user can read any order by incrementing `orderId`. No ownership check is performed.
- **Evidence:** Session token of user `qa-test-2` retrieved order `#88210` owned by `qa-test-1` with HTTP 200.
- **Impact:** Horizontal privilege escalation; an attacker can enumerate the full order history of all customers.
- **Remediation:** Enforce an ownership check (`order.accountId == session.accountId`) in the service layer and return 403 — not 404 masking, which this API's error contract does not support.
- **References:** [OWASP IDOR Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html), CWE-639

### 7. Remediation and Retest Log

| ID | Fix owner | Fix date | Retest date | Retest result | Notes |
|---|---|---|---|---|---|
| F-01 | Backend team (M. Ortiz) | 2026-11-10 | 2026-11-12 | Pass | Parameterized query deployed to staging; payloads rejected with 400 |
| F-02 | Backend team (L. Chen) | 2026-11-14 | 2026-11-18 | Pending | Fix merged, waiting for staging deploy |
