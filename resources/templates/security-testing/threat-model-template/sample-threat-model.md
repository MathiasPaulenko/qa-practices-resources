# Completed Sample — Threat Model of a Payment Service — Threat Model of a Payment Service

### 1. Scope and Metadata

| Field | Value |
|---|---|
| System | `payment-service` — card capture, PSP integration, webhook handling |
| Version | 2026-02 architecture (post-queue migration) |
| Participants | Security engineer, backend lead, QA lead |
| Date | 2026-02-18 |
| Next review | 2026-08-18 or on architecture change |

### 2. Asset Inventory

| Asset | Sensitivity | Notes |
|---|---|---|
| Card data (PAN) | Critical | Never stored; tokenized via PSP |
| PSP API credentials | Critical | In secrets manager |
| Webhook events | High | Payment status source of truth |
| Order/user mapping | Medium | PII — email, address |

### 3. Data Flows and Trust Boundaries

| Flow | Boundary crossed |
|---|---|
| Browser → checkout API | Public internet → internal |
| API → PSP (tokenize + charge) | Internal → third party |
| PSP → webhook handler | Third party → internal |
| Worker → Postgres | Internal → data layer |

### 4. STRIDE Threat Table

| Component | STRIDE | Threat | Likelihood | Impact | Risk | Mitigation | Status |
|---|---|---|---|---|---|---|---|
| Checkout API | Spoofing | Stolen session token replays payment | Medium | Critical | High | Short token TTL, device binding | Accepted |
| Webhook handler | Spoofing | Forged PSP webhook confirms fake payment | High | Critical | Critical | Signature verification + replay window | Accepted |
| Card form | Tampering | JS injection skims PAN in browser | Medium | Critical | High | PSP-hosted fields, CSP, SRI | Accepted |
| Order worker | Repudiation | "Payment never arrived" disputes | Low | Medium | Low | Immutable event log per order | Accepted |
| Postgres | Info disclosure | Read replica exposes PII | Low | High | Medium | Encryption at rest, least-privilege roles | Accepted |
| Checkout API | DoS | Card-testing bot floods charge attempts | High | Medium | High | Rate limit + CAPTCHA after 3 failures | Accepted |
| Webhook handler | EoP | Crafted payload triggers admin refund path | Low | Critical | Medium | Payload schema validation, no admin routes on handler | Accepted |

### 5. Mitigation Plan

| Threat | Countermeasure | Owner | Status |
|---|---|---|---|
| Forged webhook | HMAC signature + 5-min replay window | Backend lead | Implemented |
| PAN skimming | Migrate form to PSP-hosted fields | Frontend lead | In progress |
| Card-testing flood | Rate limit 5 req/min/IP + CAPTCHA | Security engineer | Implemented |
| Replica PII exposure | Rotate to least-privilege read role | DBA | Planned 2026-03 |

### 6. Sign-off

| Role | Name | Decision | Date |
|---|---|---|---|
| Security engineer | S. Okafor | Approved | 2026-02-18 |
| Backend lead | L. Ferrero | Approved | 2026-02-18 |
| QA lead | A. Ruiz | Approved — test cases derived from table | 2026-02-19 |

