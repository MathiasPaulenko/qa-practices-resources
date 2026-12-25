### SPA router and URL state

#### TC-001: Back and Forward restore board and task detail as one paired contract

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-001 | Back and Forward restore board and task detail as one paired contract | Authenticated fixture session; user starts on `/projects/alpha?view=board`. | board=`/projects/alpha?view=board`; task=`/projects/alpha/tasks/301` | 1. Open the Alpha board in board view.<br>2. Open task 301.<br>3. Press browser Back.<br>4. Press browser Forward. | Back returns to `/projects/alpha?view=board` with `view=board` rendered; Forward returns to task 301. The router never falls back to the list view. | companion-automated — Playwright 1.66.1 | High |

#### TC-002: Back preserves dashboard filter query state

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-002 | Back preserves dashboard filter query state | Authenticated fixture session; dashboard is available. | status=`open`; assignee=`me`; expected count=`1 visible task(s)` | 1. Open `/dashboard`.<br>2. Select Status `open` and Assignee `me`.<br>3. Open task 301.<br>4. Press browser Back. | The URL is `/dashboard?status=open&assignee=me`; both selects keep those values and the list still shows exactly one visible task. | companion-automated — Playwright 1.66.1 | High |

#### TC-003: Closing a modal replaces its URL so Back does not reopen it

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-003 | Closing a modal replaces its URL so Back does not reopen it | Authenticated fixture session; Alpha board is open. | modal query=`modal=new-task` | 1. Open `/projects/alpha?view=board`.<br>2. Open the New task modal.<br>3. Close the modal.<br>4. Press browser Back. | Closing removes `modal=new-task` with `replaceState`; Back never renders the New task dialog again. | companion-automated — Playwright 1.66.1 | Medium |

#### TC-004: A cold deep link does not invent a parent route

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-004 | A cold deep link does not invent a parent route | Authenticated fixture session; task URL is opened as the first entry in a fresh tab. | deep link=`/projects/alpha/tasks/301` | 1. Open the task deep link in a fresh browser context.<br>2. Press browser Back.<br>3. Inspect the URL and rendered route. | The browser leaves the fixture (`about:blank` in a fresh automation context) or does nothing in a real tab; it never fabricates `/projects/alpha` as a parent. | companion-automated — Playwright 1.66.1 | Medium |

#### TC-005: Intentional hash tabs use replaceState instead of flooding history

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-005 | Intentional hash tabs use replaceState instead of flooding history | Authenticated fixture session; user reaches settings from the dashboard. | hashes=`#notifications`, `#security` | 1. Open `/settings/account#notifications` from the dashboard.<br>2. Activate the Security tab.<br>3. Compare `history.length` before and after.<br>4. Press browser Back. | The tab switch updates the hash without increasing `history.length`; Back returns directly to the dashboard instead of replaying tab states. | companion-automated — Playwright 1.66.1 | Low |

#### TC-006: Broken popstate handling leaves URL and rendered route out of sync

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-006 | Broken popstate handling leaves URL and rendered route out of sync | Fixture mode cookie is `broken`; authenticated session. | mode=`broken`; board=`/projects/alpha?view=board`; task=`/projects/alpha/tasks/301` | 1. Open the board.<br>2. Open task 301.<br>3. Press browser Back.<br>4. Compare the URL with the rendered view. | The URL returns to the board while the task detail remains rendered. This negative control proves the suite can detect router/history desynchronization. | companion-automated — Playwright 1.66.1 | High |

### Forms and POST history

#### TC-007: Unsaved settings warn only while the form is dirty

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-007 | Unsaved settings warn only while the form is dirty | Authenticated fixture session; account settings form is clean. | fullName=`Ada Byron` | 1. Open `/settings/account`.<br>2. Try to navigate away before editing.<br>3. Return and change Full name to `Ada Byron`.<br>4. Press browser Back and cancel the native prompt.<br>5. Repeat and accept it. | A clean form navigates without prompting. A dirty form triggers the browser's native leave confirmation; cancel keeps the typed value, accept leaves without saving. The listener is conditional, not permanent. | manual-browser — native dialog in Chrome 159, Firefox and Safari | High |

#### TC-008: PRG submit followed by Back does not repost the settings form

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-008 | PRG submit followed by Back does not repost the settings form | Authenticated fixture session; fixture save counter is reset. | fullName=`Ada Byron`; counter=`settingsSaves` | 1. Open `/settings/account`.<br>2. Submit a changed Full name.<br>3. Wait for the 303 result `/settings/account?saved=true`.<br>4. Press browser Back.<br>5. Read `/__state`. | The browser returns to the GET form, no resubmission prompt appears, and `/__state` still reports `settingsSaves: 1`. | companion-automated — Playwright 1.66.1 | High |

#### TC-009: Non-PRG POST keeps a resubmission-risk document in history

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-009 | Non-PRG POST keeps a resubmission-risk document in history | Fixture mode is `broken`; authenticated session; settings form is open. | fullName=`Ada Byron`; mode=`broken` | 1. Submit the settings form in broken mode.<br>2. Observe that the POST itself returns the success document.<br>3. Press Back, then Forward or reload the POST result.<br>4. Record the browser dialog and server count. | The POST result remains a history document. Chrome can show `Confirm Form Resubmission`/`ERR_CACHE_MISS`; another engine may ask before re-sending. A second accepted submission increments the counter, proving why PRG or idempotency is required. | manual-browser — native resubmission UI is engine-specific | High |

### Redirects and authentication boundaries

#### TC-010: Authenticated users cannot land back on the login form

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-010 | Authenticated users cannot land back on the login form | No session cookie; correct fixture mode. | email=`qa@taskflow.local`; password=`ValidPass123!` | 1. Open `/dashboard` while logged out.<br>2. Submit valid credentials on `/login`.<br>3. Wait for the dashboard.<br>4. Press browser Back. | The attempted login URL redirects authenticated users forward to `/dashboard`; the visible end state is the dashboard, not a reusable login form. | companion-automated — Playwright 1.66.1 | High |

#### TC-011: Broken login handling exposes the login form again after Back

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-011 | Broken login handling exposes the login form again after Back | No session cookie; fixture mode is `broken`. | email=`qa@taskflow.local`; password=`ValidPass123!`; mode=`broken` | 1. Open `/dashboard` while logged out.<br>2. Submit valid credentials.<br>3. Wait for the dashboard.<br>4. Press browser Back. | The login form becomes visible even though the session is valid. This negative control proves the login boundary test is discriminating. | companion-automated — Playwright 1.66.1 | High |

#### TC-012: Back after logout cannot resurrect the authenticated dashboard

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-012 | Back after logout cannot resurrect the authenticated dashboard | Authenticated fixture session; dashboard HTML is served with `Cache-Control: no-store`. | logout=`/logout`; protected=`/dashboard` | 1. Open `/dashboard`.<br>2. Open `/logout`.<br>3. Wait for the login page.<br>4. Press browser Back. | The final URL is `/login`; no dashboard markup or authenticated task data is rendered. A restoration that bypasses this check is a security failure. | companion-automated — Playwright 1.66.1 | High |

#### TC-013: A 301 legacy redirect does not become a Back stop

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-013 | A 301 legacy redirect does not become a Back stop | Authenticated fixture session; user starts on the dashboard. | legacy=`/projects/legacy`; target=`/projects/alpha?view=board` | 1. Open `/dashboard`.<br>2. Navigate to `/projects/legacy`.<br>3. Wait for the 301 target.<br>4. Press browser Back. | Back returns to `/dashboard`; it does not stop on `/projects/legacy` or re-enter the redirect. | companion-automated — Playwright 1.66.1 | Medium |

#### TC-014: `assign` and `replace` redirect chains leave different Back targets

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-014 | `assign` and `replace` redirect chains leave different Back targets | Open the redirect-chain playground with `seed=42` after a sentinel page. | seed=`42`; chain length=`4`; modes=`assign`, `replace` | 1. Open the sentinel SPA scenario, then the redirect-chain scenario.<br>2. Run the four-step chain in `assign` mode and press Back.<br>3. Repeat in `replace` mode and press Back.<br>4. Compare the immediate URL. | In `assign`, Back lands on intermediate `step=3`. In `replace`, the chain entries are replaced and Back returns to the sentinel URL. | playground-verified — `/playground/edge-cases/redirect-chain?seed=42` | Medium |

#### TC-015: Back recovers from a full 404 document to the dashboard

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-015 | Back recovers from a full 404 document to the dashboard | Authenticated fixture session; user starts on the dashboard. | missing=`/projects/alpha/tasks/999` | 1. Open `/dashboard`.<br>2. Navigate to the deleted task URL.<br>3. Wait for the 404 document.<br>4. Press browser Back. | The dashboard renders again at `/dashboard`; the user is not trapped on the error page and no client-side error appears. | companion-automated — Playwright 1.66.1 | Medium |

#### TC-016: Returning from an external host keeps the task session intact

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-016 | Returning from an external host keeps the task session intact | Authenticated fixture session; task detail links to the external fixture host. | external=`http://127.0.0.1:4173/external`; task=`/projects/alpha/tasks/301` | 1. Open task 301 on `localhost:4173`.<br>2. Follow the external documentation link on `127.0.0.1`.<br>3. Press browser Back. | The browser returns to the task on `localhost:4173`; the session is still valid and the detail renders without a login redirect. | companion-automated — Playwright 1.66.1 | Medium |

### BFCache document restoration

#### TC-017: A BFCache restoration resurrects form state and freezes timers

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-017 | A BFCache restoration resurrects form state and freezes timers | History-restoration playground is open with optional trackers declined; custom Chrome probe re-enables BFCache. | note=`browser-state-note-042`; away wait≈`1200 ms`; Chrome=`159.0.8154.113` | 1. Fill the deterministic note.<br>2. Navigate to the separate document.<br>3. Wait about 1.2 seconds.<br>4. Return with browser Back.<br>5. Inspect `data-persisted`, `data-form-restored`, the lifecycle log and `data-timer-jump-ms`. | `data-persisted=true`, `data-form-restored=true`, no second `load` appears between `pagehide` and the resumed `pageshow`, and the timer jump is approximately the away time rather than zero. | unsupported-probe — custom Chrome 159 launch; not a stable stock Playwright regression test | High |

#### TC-018: The unload veto is browser physics, not a portable contract

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-018 | The unload veto is browser physics, not a portable contract | History-restoration playground is open in a browser that reports its unload behavior. | Chrome=`159.0.8154.113`; veto=`real unload listener` | 1. Arm the unload veto.<br>2. Fill the note and navigate away.<br>3. Return with Back.<br>4. Read `data-unload-fired`, `data-persisted` and the veto report. | In the measured Chrome 159 probe, `data-unload-fired=false` while `data-persisted=true`: the deprecated handler did not run and did not veto restoration. Treat other engines as separate measurements. | unsupported-probe — engine-dependent, not a cross-browser assertion | Medium |

#### TC-019: `no-store` authenticated HTML must not expose stale content after logout

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-019 | `no-store` authenticated HTML must not expose stale content after logout | Real browser with normal cache behavior; protected HTML uses `Cache-Control: no-store`; user can log out. | header=`Cache-Control: no-store`; protected=`/dashboard` | 1. Open the authenticated dashboard.<br>2. Log out in the same tab.<br>3. Press Back.<br>4. Inspect whether a document was restored and whether the app revalidates on `pageshow`.<br>5. Repeat in Chrome, Firefox and Safari. | The protected dashboard is not reusable after logout. If any engine restores a visual document, a `pageshow` guard must immediately redirect or blank sensitive content; server-side session validity is the deciding oracle. | manual-browser — real cache physics; stock Playwright is not evidence | High |

### Cross-browser and device gestures

#### TC-020: Mobile swipe and system Back preserve the board contract

| Test Case ID | Scenario | Preconditions | Test Data | Steps | Expected Result | Automation Notes | Priority |
|---|---|---|---|---|---|---|---|
| TC-020 | Mobile swipe and system Back preserve the board contract | Physical Android phone and iPhone; authenticated test account; board and task routes reachable. | devices=`Android system Back`, `iOS Safari edge swipe` | 1. Open the board on a physical device.<br>2. Open task 301.<br>3. Use Android system Back or iOS edge swipe.<br>4. Repeat after rotating the device.<br>5. Inspect URL, view mode, zoom and scroll. | The previous route renders without a blank panel, zoom jump or filter reset. Record browser, OS and gesture separately because gesture interception is device physics. | manual-device — physical gesture required | Medium |
