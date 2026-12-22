# Visual Regression Baseline — Completed Sample

Docs site (public documentation portal, no auth) on BackstopJS 6.3.23 in GitHub Actions.

## 1. Tool Configuration

| Field | Details |
|---|---|
| **Tool** | BackstopJS |
| **Version** | 6.3.23 |
| **CI integration** | GitHub Actions |
| **Snapshot storage** | `backstop_data/` committed to repo |
| **Approval mode** | Strict manual |

## 2. Baseline Screenshots

| Page / Component | Viewport | Baseline Date | Status | Owner |
|---|---|---|---|---|
| Home | Desktop 1920x1080 | 2026-11-10 | Approved | Lucía Ramírez |
| Home | Mobile 375x667 | 2026-11-10 | Approved | Lucía Ramírez |
| Install guide | Desktop 1920x1080 | 2026-11-10 | Approved | Marc Vidal |
| Install guide | Mobile 375x667 | 2026-11-10 | Approved | Marc Vidal |
| Topic: API | Desktop 1920x1080 | 2026-11-10 | Approved | Nadia Fuentes |
| Topic: CLI | Desktop 1920x1080 | 2026-11-10 | Approved | Nadia Fuentes |
| Topic: Config | Desktop 1920x1080 | 2026-11-10 | Approved | Pau Serra |
| Changelog | Desktop 1920x1080 | 2026-11-10 | Approved | Pau Serra |
| Home | Tablet 768x1024 | 2026-11-10 | Approved | Lucía Ramírez |
| Changelog | Mobile 375x667 | 2026-11-10 | Approved | Pau Serra |

## 3. Comparison Settings

| Setting | Value | Notes |
|---|---|---|
| **Diff threshold** | 0.1% | All pages except changelog |
| **Changelog threshold** | 0.4% | Timestamped entries shift daily |
| **Anti-aliasing** | Ignore | |
| **Ignore colors** | No | Color changes are real regressions |
| **Animation handling** | Disabled via injected CSS | |

## 4. Ignore Regions

| Page | Region | Selector | Reason |
|---|---|---|---|
| Changelog | Entry dates | `.changelog-date` | Updates daily |
| Search | Result list | `.algolia-search-results` | Index freshness varies |
| Global | Sponsor slots | `.ad-slot` | Creatives rotate |

## 5. Decision Log

| Date | Page | Diff % | Finding | Decision | Ticket |
|---|---|---|---|---|---|
| 2026-11-18 | Home | 0.62% | 8px left margin on code blocks — Tailwind upgrade changed `.prose pre` padding | Rejected — real regression | FE-118 |
| 2026-11-15 | Install | 0.03% | Anti-aliasing noise after CI image update | Approved — re-baselined | — |

## 6. Sign-off

| Role | Name | Date | Decision |
|---|---|---|---|
| QA Lead | Lucía Ramírez | 2026-11-19 | Baseline policy approved |
| Designer | Marc Vidal | 2026-11-19 | Reviewed FE-118 diff |
| DevOps | Pau Serra | 2026-11-19 | CI integration verified |
